import json
import os
import random
import sys
import time
from typing import Dict, List, Optional, Set


QUESTIONS_FILE = "questions.json"
HIGHSCORE_FILE = "highscore.json"
TIME_LIMIT_SECONDS = 12
OPTION_KEYS = ["A", "B", "C", "D"]

# Progressive prize ladder. One level is awarded per correct answer.
PRIZE_LEVELS = [
    1000,
    2000,
    5000,
    10000,
    20000,
    40000,
    80000,
    160000,
    320000,
    640000,
    1250000,
    2500000,
    5000000,
    7500000,
    10000000,
]


def play_sound(event: str) -> None:
    """Play simple event sounds using winsound on Windows, else a safe fallback."""
    try:
        import winsound  # Windows-only standard library

        if event == "correct":
            winsound.Beep(900, 150)
            winsound.Beep(1150, 120)
        elif event == "wrong":
            winsound.Beep(400, 350)
        elif event == "win":
            winsound.Beep(900, 130)
            winsound.Beep(1100, 130)
            winsound.Beep(1400, 180)
    except Exception:
        # Cross-platform fallback when winsound is unavailable.
        print("\a", end="")


def timed_input(prompt: str, timeout_seconds: float) -> Optional[str]:
    """Get user input with timeout. Returns None if time expires."""
    if timeout_seconds <= 0:
        return None

    if os.name == "nt":
        return timed_input_windows(prompt, timeout_seconds)

    return timed_input_unix(prompt, timeout_seconds)


def timed_input_windows(prompt: str, timeout_seconds: float) -> Optional[str]:
    """Windows-specific timed input using msvcrt keyboard polling."""
    import msvcrt

    sys.stdout.write(prompt)
    sys.stdout.flush()

    typed_chars: List[str] = []
    deadline = time.time() + timeout_seconds

    while time.time() < deadline:
        if msvcrt.kbhit():
            char = msvcrt.getwch()

            # Handle special keys (arrow, function keys) by consuming next code.
            if char in ("\x00", "\xe0"):
                if msvcrt.kbhit():
                    msvcrt.getwch()
                continue

            if char in ("\r", "\n"):
                print()
                return "".join(typed_chars).strip()

            if char in ("\b", "\x7f"):
                if typed_chars:
                    typed_chars.pop()
                    sys.stdout.write("\b \b")
                    sys.stdout.flush()
                continue

            if char == "\x03":
                raise KeyboardInterrupt

            typed_chars.append(char)
            sys.stdout.write(char)
            sys.stdout.flush()

        time.sleep(0.03)

    print()
    return None


def timed_input_unix(prompt: str, timeout_seconds: float) -> Optional[str]:
    """UNIX-like timed input using select when available."""
    try:
        import select

        sys.stdout.write(prompt)
        sys.stdout.flush()
        readable, _, _ = select.select([sys.stdin], [], [], timeout_seconds)
        if readable:
            return sys.stdin.readline().strip()
        print()
        return None
    except Exception:
        # Fallback to regular input if select is unavailable.
        return input(prompt).strip()


def load_questions(path: str) -> List[Dict]:
    """Load and validate question data from JSON."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"Question file not found: {path}")

    with open(path, "r", encoding="utf-8") as file:
        raw_data = json.load(file)

    if not isinstance(raw_data, list):
        raise ValueError("Question JSON must be a list of question objects.")

    valid_questions: List[Dict] = []
    for index, item in enumerate(raw_data, start=1):
        if not isinstance(item, dict):
            print(f"Skipping question #{index}: invalid object type.")
            continue

        try:
            question_text = str(item["question"]).strip()
            options = item["options"]
            correct_answer = str(item["correct_answer"]).strip().upper()
            difficulty = str(item["difficulty"]).strip().lower()
        except KeyError as missing_key:
            print(f"Skipping question #{index}: missing field {missing_key}.")
            continue

        if not question_text:
            print(f"Skipping question #{index}: empty question text.")
            continue

        if not isinstance(options, list) or len(options) != 4:
            print(f"Skipping question #{index}: options must contain exactly 4 values.")
            continue

        normalized_options = [str(option).strip() for option in options]
        if any(not option for option in normalized_options):
            print(f"Skipping question #{index}: one or more options are empty.")
            continue

        if correct_answer not in OPTION_KEYS:
            print(f"Skipping question #{index}: correct_answer must be one of A/B/C/D.")
            continue

        if difficulty not in {"easy", "medium", "hard"}:
            print(f"Skipping question #{index}: difficulty must be easy/medium/hard.")
            continue

        valid_questions.append(
            {
                "question": question_text,
                "options": normalized_options,
                "correct_answer": correct_answer,
                "difficulty": difficulty,
            }
        )

    if not valid_questions:
        raise ValueError("No valid questions were loaded from JSON.")

    return valid_questions


def load_high_score(path: str) -> int:
    """Load high score from JSON file. Returns 0 if file is missing/invalid."""
    if not os.path.exists(path):
        return 0

    try:
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)
        score = int(data.get("high_score", 0))
        return max(0, score)
    except Exception:
        return 0


def save_high_score(path: str, score: int) -> None:
    """Persist high score safely to disk."""
    with open(path, "w", encoding="utf-8") as file:
        json.dump({"high_score": int(score)}, file, indent=2)


def choose_difficulty() -> str:
    """Ask player to choose a valid difficulty level."""
    while True:
        difficulty = input("Choose difficulty (easy / medium / hard): ").strip().lower()
        if difficulty in {"easy", "medium", "hard"}:
            return difficulty
        print("Invalid choice. Please type easy, medium, or hard.")


def normalize_answer(raw_answer: str) -> str:
    """Convert user answers like 1/2/3/4 or a/b/c/d into A/B/C/D."""
    cleaned = raw_answer.strip().upper()
    numeric_map = {"1": "A", "2": "B", "3": "C", "4": "D"}
    if cleaned in numeric_map:
        return numeric_map[cleaned]
    return cleaned


def show_question(question_data: Dict, removed_options: Set[str]) -> None:
    """Print one question and current visible options."""
    print("\nQuestion:")
    print(question_data["question"])
    print("Options:")
    for index, option_text in enumerate(question_data["options"]):
        key = OPTION_KEYS[index]
        if key in removed_options:
            print(f"  {key}. [Removed by 50-50]")
        else:
            print(f"  {key}. {option_text}")


def get_correct_option_text(question_data: Dict) -> str:
    """Return full correct option text for feedback."""
    correct_key = question_data["correct_answer"]
    option_index = OPTION_KEYS.index(correct_key)
    return question_data["options"][option_index]


def apply_fifty_fifty(question_data: Dict) -> Set[str]:
    """Pick two wrong options to hide for 50-50 lifeline."""
    correct_key = question_data["correct_answer"]
    wrong_keys = [key for key in OPTION_KEYS if key != correct_key]
    return set(random.sample(wrong_keys, 2))


def ask_with_timer(
    question_data: Dict,
    time_limit_seconds: int,
    fifty_available: bool,
    skip_available: bool,
) -> tuple[str, bool, bool]:
    """
    Handle one question with timer and lifeline commands.

    Returns:
    - result: "CORRECT" | "WRONG" | "TIMEOUT" | "SKIP"
    - updated_fifty_available
    - updated_skip_available
    """
    removed_options: Set[str] = set()
    question_deadline = time.time() + time_limit_seconds

    while True:
        time_left = int(max(0, question_deadline - time.time()))
        if time_left <= 0:
            return "TIMEOUT", fifty_available, skip_available

        show_question(question_data, removed_options)

        lifeline_text_parts = []
        lifeline_text_parts.append("50-50: available" if fifty_available else "50-50: used")
        lifeline_text_parts.append("skip: available" if skip_available else "skip: used")
        print("Lifelines -> " + " | ".join(lifeline_text_parts))

        answer = timed_input(
            f"Your answer (A/B/C/D or 1/2/3/4, 50, skip) [{time_left}s]: ",
            time_left,
        )

        if answer is None:
            return "TIMEOUT", fifty_available, skip_available

        answer_clean = answer.strip().lower()

        if answer_clean == "50":
            if not fifty_available:
                print("You already used the 50-50 lifeline.")
                continue
            removed_options = apply_fifty_fifty(question_data)
            print("50-50 applied. Two wrong options were removed.")
            fifty_available = False
            continue

        if answer_clean in {"skip", "s"}:
            if not skip_available:
                print("You already used the skip lifeline.")
                continue
            skip_available = False
            return "SKIP", fifty_available, skip_available

        normalized_answer = normalize_answer(answer)
        if normalized_answer not in OPTION_KEYS:
            print("Invalid input. Enter A/B/C/D, 1/2/3/4, 50, or skip.")
            continue

        if normalized_answer in removed_options:
            print("That option was removed by 50-50. Pick another option.")
            continue

        if normalized_answer == question_data["correct_answer"]:
            return "CORRECT", fifty_available, skip_available

        return "WRONG", fifty_available, skip_available


def play_game(questions: List[Dict], high_score: int) -> int:
    """Run one full game session and return final winnings."""
    difficulty = choose_difficulty()

    available_questions = [q for q in questions if q["difficulty"] == difficulty]
    random.shuffle(available_questions)

    if not available_questions:
        print(f"No questions found for difficulty: {difficulty}")
        return 0

    question_count = min(len(available_questions), len(PRIZE_LEVELS))
    game_questions = available_questions[:question_count]

    print(f"\nStarting KBC Quiz ({difficulty.upper()})")
    print(f"Total Questions: {question_count}")
    print(f"Current High Score: Rs. {high_score:,}")

    winnings = 0
    fifty_available = True
    skip_available = True

    for index, question_data in enumerate(game_questions, start=1):
        level_prize = PRIZE_LEVELS[index - 1]

        print("\n" + "=" * 60)
        print(f"Question {index}/{question_count} | Prize for this question: Rs. {level_prize:,}")
        print(f"Current Guaranteed Winnings: Rs. {winnings:,}")

        result, fifty_available, skip_available = ask_with_timer(
            question_data,
            TIME_LIMIT_SECONDS,
            fifty_available,
            skip_available,
        )

        if result == "SKIP":
            print("Skipped. Moving to next question. No prize added for this round.")
            continue

        if result == "TIMEOUT":
            print("\nTime is up. That counts as a wrong answer.")
            correct_key = question_data["correct_answer"]
            correct_text = get_correct_option_text(question_data)
            print(f"Correct answer was: {correct_key}. {correct_text}")
            play_sound("wrong")
            break

        if result == "WRONG":
            print("\nWrong answer.")
            correct_key = question_data["correct_answer"]
            correct_text = get_correct_option_text(question_data)
            print(f"Correct answer was: {correct_key}. {correct_text}")
            play_sound("wrong")
            break

        if result == "CORRECT":
            winnings = level_prize
            print(f"Correct answer! You won Rs. {level_prize:,}.")
            print(f"Total Winnings: Rs. {winnings:,}")
            play_sound("correct")
            continue

    # Win sound when player reaches the final question successfully.
    if winnings == PRIZE_LEVELS[question_count - 1] and question_count > 0:
        print("\nAmazing! You completed all available questions in this run.")
        play_sound("win")

    return winnings


def show_intro() -> None:
    """Display game title and rules."""
    print("=" * 60)
    print("WELCOME TO KBC CLI QUIZ GAME")
    print("=" * 60)
    print("Rules:")
    print("1. Every question has 4 options (A/B/C/D).")
    print(f"2. You must answer within {TIME_LIMIT_SECONDS} seconds.")
    print("3. Wrong or timeout ends the game immediately.")
    print("4. Lifelines: one-time 50-50 and one-time skip.")
    print("5. Prize money increases with every correct answer.")
    print("=" * 60)


def ask_play_again() -> bool:
    """Ask whether the user wants another round."""
    while True:
        answer = input("\nDo you want to play again? (y/n): ").strip().lower()
        if answer in {"y", "yes"}:
            return True
        if answer in {"n", "no"}:
            return False
        print("Please enter y or n.")


def main() -> None:
    """Program entry point."""
    show_intro()

    try:
        questions = load_questions(QUESTIONS_FILE)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as error:
        print(f"Could not start game: {error}")
        return

    high_score = load_high_score(HIGHSCORE_FILE)
    print(f"Current High Score: Rs. {high_score:,}")

    while True:
        try:
            final_winnings = play_game(questions, high_score)
        except KeyboardInterrupt:
            print("\n\nGame interrupted by user.")
            break

        print("\n" + "=" * 60)
        print(f"Game Over. Your final winnings: Rs. {final_winnings:,}")

        if final_winnings > high_score:
            high_score = final_winnings
            save_high_score(HIGHSCORE_FILE, high_score)
            print(f"New High Score! Rs. {high_score:,}")
            play_sound("win")
        else:
            print(f"High Score remains: Rs. {high_score:,}")

        if not ask_play_again():
            break

    print("\nThanks for playing KBC CLI Quiz Game.")


if __name__ == "__main__":
    main()
