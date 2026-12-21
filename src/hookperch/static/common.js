const VISITS_KEY = "hookperch_visits";
const COPIED_MESSAGE_MILLISECONDS = 1500;
const TIME_FORMATS = {
  full: { dateStyle: "medium", timeStyle: "short" },
  precise: { dateStyle: "medium", timeStyle: "medium" },
  clock: { hour: "2-digit", minute: "2-digit", second: "2-digit" },
};

function showLocalTimes(root) {
  for (const element of root.querySelectorAll("time[data-format]")) {
    element.textContent = formatTime(new Date(element.dateTime), element.dataset.format);
  }
}

function formatTime(date, format) {
  return new Intl.DateTimeFormat(document.documentElement.lang, TIME_FORMATS[format]).format(date);
}

function readVisits() {
  try {
    const visits = JSON.parse(localStorage.getItem(VISITS_KEY));
    return Array.isArray(visits)
      ? visits.filter((visit) => visit.expiresAt * 1000 > Date.now())
      : [];
  } catch (error) {
    if (error instanceof SyntaxError || error instanceof DOMException) {
      return [];
    }
    throw error;
  }
}

function saveVisits(visits) {
  try {
    localStorage.setItem(VISITS_KEY, JSON.stringify(visits));
  } catch (error) {
    if (!(error instanceof DOMException)) {
      throw error;
    }
  }
}

function forgetVisit(path) {
  saveVisits(readVisits().filter((visit) => visit.path !== path));
}

async function copyFrom(button) {
  const source = document.getElementById(button.dataset.copy);
  if (navigator.clipboard) {
    await navigator.clipboard.writeText(source.textContent);
  } else {
    copyWithSelection(source.textContent);
  }
  const label = button.textContent;
  button.textContent = button.dataset.copied;
  button.disabled = true;
  setTimeout(() => {
    button.textContent = label;
    button.disabled = false;
  }, COPIED_MESSAGE_MILLISECONDS);
}

function copyWithSelection(text) {
  const field = document.createElement("textarea");
  field.value = text;
  document.body.append(field);
  field.select();
  document.execCommand("copy");
  field.remove();
}

document.addEventListener("click", (event) => {
  const button = event.target.closest("[data-copy]");
  if (button) {
    copyFrom(button);
  }
});

showLocalTimes(document);
