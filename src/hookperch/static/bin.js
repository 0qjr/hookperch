const POLLING_MILLISECONDS = 5000;
const POLLS_BEFORE_RECONNECTION = 6;
const REGIONS = ["requests", "detail"];
const bin = document.getElementById("bin");
const liveStatus = document.getElementById("live-status");
let isRefreshing = false;
let needsRefresh = false;
let events;

function rememberVisit() {
  const visit = {
    path: bin.dataset.path,
    sendId: bin.dataset.sendId,
    expiresAt: Number(bin.dataset.expiresAt),
  };
  forgetVisit(visit.path);
  saveVisits([visit, ...readVisits()]);
}

function showStatus(name) {
  liveStatus.dataset.state = name;
  liveStatus.textContent = liveStatus.dataset[name];
}

async function refresh() {
  if (isRefreshing) {
    needsRefresh = true;
    return;
  }
  isRefreshing = true;
  try {
    await loadPage(`${bin.dataset.path}${location.search}`);
  } finally {
    isRefreshing = false;
  }
  if (needsRefresh) {
    needsRefresh = false;
    await refresh();
  }
}

async function loadPage(address) {
  const response = await fetch(address).catch(() => null);
  if (response?.status === 404) {
    leave();
  } else if (response?.ok) {
    const page = new DOMParser().parseFromString(await response.text(), "text/html");
    REGIONS.forEach((id) => replaceRegion(id, page));
  }
}

function replaceRegion(id, page) {
  const current = document.getElementById(id);
  const received = page.getElementById(id);
  const isSameRequest = id === "detail" && current.dataset.request === received.dataset.request;
  if (isSameRequest) {
    return;
  }
  const focusedRequest = current.contains(document.activeElement)
    ? document.activeElement.dataset.request
    : undefined;
  const replacement = document.importNode(received, true);
  showLocalTimes(replacement);
  current.replaceWith(replacement);
  if (focusedRequest) {
    replacement.querySelector(`[data-request="${focusedRequest}"]`)?.focus();
  }
}

function leave() {
  forgetVisit(bin.dataset.path);
  location.replace(bin.dataset.path);
}

function connect() {
  showStatus("connecting");
  events = new EventSource(bin.dataset.events);
  events.addEventListener("open", () => {
    showStatus("live");
    refresh();
  });
  events.addEventListener("change", refresh);
  events.addEventListener("gone", () => {
    events.close();
    leave();
  });
  events.addEventListener("error", () => {
    if (events.readyState === EventSource.CLOSED) {
      pollRegularly();
    } else {
      showStatus("connecting");
    }
  });
}

function pollRegularly() {
  showStatus("polling");
  refresh();
  let polls = 0;
  const timer = setInterval(() => {
    polls += 1;
    if (polls === POLLS_BEFORE_RECONNECTION) {
      clearInterval(timer);
      connect();
    } else {
      refresh();
    }
  }, POLLING_MILLISECONDS);
}

document.addEventListener("click", (event) => {
  const link = event.target.closest("a[data-request]");
  if (link && !event.ctrlKey && !event.metaKey && !event.shiftKey) {
    event.preventDefault();
    history.pushState(null, "", link.href);
    refresh();
  }
});

addEventListener("popstate", refresh);

document.getElementById("delete-url").addEventListener("submit", () => {
  events.close();
  forgetVisit(bin.dataset.path);
});

rememberVisit();
connect();
