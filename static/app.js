const TIME_LIMIT_SECONDS = 12;
const OPTION_KEYS = ["A", "B", "C", "D"];
const PRIZE_LEVELS = [
  1000, 2000, 5000, 10000, 20000,
  40000, 80000, 160000, 320000, 640000,
  1250000, 2500000, 5000000, 7500000, 10000000,
];

const state = {
  allQuestions: [],
  questions: [],
  difficulty: "easy",
  index: 0,
  winnings: 0,
  highScore: Number(localStorage.getItem("kbcHighScore") || 0),
  timerValue: TIME_LIMIT_SECONDS,
  timerId: null,
  fiftyUsed: false,
  skipUsed: false,
  removedOptions: new Set(),
  answered: false,
};

const ui = {
  startScreen: document.getElementById("startScreen"),
  gameScreen: document.getElementById("gameScreen"),
  resultScreen: document.getElementById("resultScreen"),
  questionProgress: document.getElementById("questionProgress"),
  timer: document.getElementById("timer"),
  currentWinnings: document.getElementById("currentWinnings"),
  highScore: document.getElementById("highScore"),
  difficultyTag: document.getElementById("difficultyTag"),
  questionText: document.getElementById("questionText"),
  optionsContainer: document.getElementById("optionsContainer"),
  feedback: document.getElementById("feedback"),
  prizeLadder: document.getElementById("prizeLadder"),
  fiftyBtn: document.getElementById("fiftyBtn"),
  skipBtn: document.getElementById("skipBtn"),
  resultTitle: document.getElementById("resultTitle"),
  resultMessage: document.getElementById("resultMessage"),
  playAgainBtn: document.getElementById("playAgainBtn"),
};

function formatCurrency(amount) {
  return `Rs. ${Number(amount).toLocaleString("en-IN")}`;
}

function playSound(type) {
  const AudioContextClass = window.AudioContext || window.webkitAudioContext;
  if (!AudioContextClass) {
    return;
  }

  const audioCtx = new AudioContextClass();
  const now = audioCtx.currentTime;

  const tones = {
    correct: [880, 1046],
    wrong: [260],
    win: [880, 1175, 1400],
  };

  (tones[type] || []).forEach((frequency, index) => {
    const oscillator = audioCtx.createOscillator();
    const gainNode = audioCtx.createGain();

    oscillator.type = "sine";
    oscillator.frequency.value = frequency;
    oscillator.connect(gainNode);
    gainNode.connect(audioCtx.destination);

    const startAt = now + index * 0.09;
    gainNode.gain.setValueAtTime(0.0001, startAt);
    gainNode.gain.exponentialRampToValueAtTime(0.15, startAt + 0.01);
    gainNode.gain.exponentialRampToValueAtTime(0.0001, startAt + 0.12);

    oscillator.start(startAt);
    oscillator.stop(startAt + 0.13);
  });

  setTimeout(() => {
    audioCtx.close().catch(() => {});
  }, 500);
}

function shuffleArray(array) {
  const copy = [...array];
  for (let i = copy.length - 1; i > 0; i -= 1) {
    const j = Math.floor(Math.random() * (i + 1));
    [copy[i], copy[j]] = [copy[j], copy[i]];
  }
  return copy;
}

function updateTopStats() {
  ui.highScore.textContent = formatCurrency(state.highScore);
  ui.currentWinnings.textContent = formatCurrency(state.winnings);
  ui.questionProgress.textContent = `${state.index + 1} / ${state.questions.length}`;
  ui.timer.textContent = `${state.timerValue}s`;
}

function renderPrizeLadder() {
  const items = PRIZE_LEVELS.slice(0, state.questions.length)
    .map((amount, idx) => {
      const activeClass = idx === state.index ? "active" : "";
      return `<li class="${activeClass}">Q${idx + 1}: ${formatCurrency(amount)}</li>`;
    })
    .reverse()
    .join("");

  ui.prizeLadder.innerHTML = items;
}

function setFeedback(text, mood = "neutral") {
  ui.feedback.classList.remove("good", "bad");
  if (mood === "good") {
    ui.feedback.classList.add("good");
  }
  if (mood === "bad") {
    ui.feedback.classList.add("bad");
  }
  ui.feedback.textContent = text;
}

function stopTimer() {
  if (state.timerId) {
    clearInterval(state.timerId);
    state.timerId = null;
  }
}

function startTimer() {
  stopTimer();
  state.timerValue = TIME_LIMIT_SECONDS;
  ui.timer.textContent = `${state.timerValue}s`;

  state.timerId = setInterval(() => {
    state.timerValue -= 1;
    ui.timer.textContent = `${state.timerValue}s`;

    if (state.timerValue <= 3) {
      ui.timer.style.color = "#8f1f13";
    } else {
      ui.timer.style.color = "#b84020";
    }

    if (state.timerValue <= 0) {
      stopTimer();
      handleTimeout();
    }
  }, 1000);
}

function getCurrentQuestion() {
  return state.questions[state.index];
}

function buildOptionButton(key, optionText) {
  const button = document.createElement("button");
  button.className = "option-btn";
  button.dataset.key = key;
  button.textContent = `${key}. ${optionText}`;
  button.addEventListener("click", () => handleAnswerClick(key));
  return button;
}

function renderCurrentQuestion() {
  const question = getCurrentQuestion();
  if (!question) {
    return;
  }

  state.answered = false;
  state.removedOptions = new Set();

  ui.difficultyTag.textContent = `Difficulty: ${state.difficulty.toUpperCase()}`;
  ui.questionText.textContent = question.question;
  ui.optionsContainer.innerHTML = "";

  question.options.forEach((optionText, idx) => {
    const key = OPTION_KEYS[idx];
    const optionBtn = buildOptionButton(key, optionText);
    ui.optionsContainer.appendChild(optionBtn);
  });

  ui.fiftyBtn.disabled = state.fiftyUsed;
  ui.skipBtn.disabled = state.skipUsed;

  renderPrizeLadder();
  updateTopStats();
  setFeedback("Select an option to answer.");
  startTimer();
}

function disableAllOptions() {
  const buttons = ui.optionsContainer.querySelectorAll(".option-btn");
  buttons.forEach((btn) => {
    btn.disabled = true;
  });
}

function markCorrectAndWrong(chosenKey, correctKey) {
  const buttons = ui.optionsContainer.querySelectorAll(".option-btn");
  buttons.forEach((btn) => {
    const key = btn.dataset.key;
    if (key === correctKey) {
      btn.classList.add("correct");
    }
    if (key === chosenKey && chosenKey !== correctKey) {
      btn.classList.add("wrong");
    }
  });
}

function proceedToNextQuestion() {
  state.index += 1;
  if (state.index >= state.questions.length) {
    finishGame("win", "Outstanding! You cleared all questions.");
    return;
  }
  renderCurrentQuestion();
}

function handleAnswerClick(chosenKey) {
  if (state.answered || state.removedOptions.has(chosenKey)) {
    return;
  }

  state.answered = true;
  stopTimer();

  const question = getCurrentQuestion();
  const correctKey = question.correct_answer;
  const correctText = question.options[OPTION_KEYS.indexOf(correctKey)];

  disableAllOptions();
  markCorrectAndWrong(chosenKey, correctKey);

  if (chosenKey === correctKey) {
    state.winnings = PRIZE_LEVELS[state.index];
    updateTopStats();
    setFeedback("Correct! Great answer.", "good");
    playSound("correct");
    setTimeout(proceedToNextQuestion, 950);
  } else {
    setFeedback(`Wrong answer. Correct was ${correctKey}: ${correctText}`, "bad");
    playSound("wrong");
    setTimeout(() => {
      finishGame("lose", `Wrong answer. Correct was ${correctKey}: ${correctText}`);
    }, 1100);
  }
}

function handleTimeout() {
  if (state.answered) {
    return;
  }

  state.answered = true;
  const question = getCurrentQuestion();
  const correctKey = question.correct_answer;
  const correctText = question.options[OPTION_KEYS.indexOf(correctKey)];

  disableAllOptions();
  markCorrectAndWrong("", correctKey);
  setFeedback(`Time up! Correct was ${correctKey}: ${correctText}`, "bad");
  playSound("wrong");

  setTimeout(() => {
    finishGame("timeout", `Time up! Correct was ${correctKey}: ${correctText}`);
  }, 1100);
}

function useFiftyFifty() {
  if (state.fiftyUsed || state.answered) {
    return;
  }

  const question = getCurrentQuestion();
  const wrongKeys = OPTION_KEYS.filter((key) => key !== question.correct_answer);
  const shuffledWrong = shuffleArray(wrongKeys);
  const removeKeys = shuffledWrong.slice(0, 2);

  state.fiftyUsed = true;
  removeKeys.forEach((key) => state.removedOptions.add(key));

  const buttons = ui.optionsContainer.querySelectorAll(".option-btn");
  buttons.forEach((btn) => {
    if (state.removedOptions.has(btn.dataset.key)) {
      btn.classList.add("removed");
      btn.disabled = true;
    }
  });

  ui.fiftyBtn.disabled = true;
  setFeedback("50-50 used. Two wrong options removed.");
}

function useSkip() {
  if (state.skipUsed || state.answered) {
    return;
  }

  state.skipUsed = true;
  ui.skipBtn.disabled = true;
  stopTimer();
  setFeedback("Question skipped. No prize added for this question.");

  setTimeout(proceedToNextQuestion, 650);
}

function finishGame(resultType, message) {
  stopTimer();
  ui.gameScreen.classList.add("hidden");
  ui.resultScreen.classList.remove("hidden");

  if (resultType === "win") {
    ui.resultTitle.textContent = "Champion!";
    playSound("win");
  } else {
    ui.resultTitle.textContent = "Game Over";
  }

  if (state.winnings > state.highScore) {
    state.highScore = state.winnings;
    localStorage.setItem("kbcHighScore", String(state.highScore));
    ui.resultMessage.textContent = `${message}\nNew High Score: ${formatCurrency(state.highScore)}`;
  } else {
    ui.resultMessage.textContent = `${message}\nFinal Winnings: ${formatCurrency(state.winnings)}`;
  }

  updateTopStats();
}

function startGame(difficulty) {
  state.difficulty = difficulty;
  state.index = 0;
  state.winnings = 0;
  state.fiftyUsed = false;
  state.skipUsed = false;
  state.removedOptions = new Set();

  const filtered = state.allQuestions.filter(
    (q) => String(q.difficulty).toLowerCase() === difficulty
  );

  if (filtered.length === 0) {
    alert(`No questions available for ${difficulty}.`);
    return;
  }

  state.questions = shuffleArray(filtered).slice(0, PRIZE_LEVELS.length);

  ui.startScreen.classList.add("hidden");
  ui.resultScreen.classList.add("hidden");
  ui.gameScreen.classList.remove("hidden");

  renderCurrentQuestion();
}

async function loadQuestions() {
  const response = await fetch("/questions.json", { cache: "no-store" });
  if (!response.ok) {
    throw new Error("Could not load questions.json");
  }

  const data = await response.json();
  if (!Array.isArray(data)) {
    throw new Error("questions.json should contain an array of questions");
  }

  state.allQuestions = data
    .map((item) => ({
      question: String(item.question || "").trim(),
      options: Array.isArray(item.options) ? item.options.map((v) => String(v)) : [],
      correct_answer: String(item.correct_answer || "").trim().toUpperCase(),
      difficulty: String(item.difficulty || "").trim().toLowerCase(),
    }))
    .filter(
      (q) =>
        q.question &&
        q.options.length === 4 &&
        OPTION_KEYS.includes(q.correct_answer) &&
        ["easy", "medium", "hard"].includes(q.difficulty)
    );

  if (state.allQuestions.length === 0) {
    throw new Error("No valid questions found in questions.json");
  }
}

function bindEvents() {
  document.querySelectorAll(".difficulty-btn").forEach((button) => {
    button.addEventListener("click", () => {
      const difficulty = button.dataset.difficulty;
      startGame(difficulty);
    });
  });

  ui.fiftyBtn.addEventListener("click", useFiftyFifty);
  ui.skipBtn.addEventListener("click", useSkip);

  ui.playAgainBtn.addEventListener("click", () => {
    ui.resultScreen.classList.add("hidden");
    ui.startScreen.classList.remove("hidden");
    setFeedback("Select an option to answer.");
    stopTimer();
  });
}

async function init() {
  ui.highScore.textContent = formatCurrency(state.highScore);
  bindEvents();

  try {
    await loadQuestions();
  } catch (error) {
    ui.startScreen.innerHTML = `
      <h2>Unable to start game</h2>
      <p>${error.message}</p>
      <p>Make sure Flask app is running and questions.json exists.</p>
    `;
  }
}

init();
