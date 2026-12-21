function showVisits() {
  const visits = readVisits();
  const list = document.getElementById("visit-list");
  list.replaceChildren(...visits.map((visit) => createVisitItem(visit, list.dataset.expires)));
  document.getElementById("visits").hidden = visits.length === 0;
}

function createVisitItem(visit, expiresLabel) {
  const link = document.createElement("a");
  link.href = new URL(visit.path, location.origin).pathname;
  link.textContent = `/in/${visit.sendId}`;
  const expiry = document.createElement("span");
  expiry.className = "secondary";
  expiry.textContent = `${expiresLabel} ${formatTime(new Date(visit.expiresAt * 1000), "full")}`;
  const item = document.createElement("li");
  item.append(link, expiry);
  return item;
}

showVisits();
addEventListener("pageshow", showVisits);
