const API_URL = "/api/tasks/?page_size=60";
const COLUMNS = [["todo", "Bajarilishi kerak"], ["doing", "Jarayonda"], ["done", "Bajarildi"]];

function renderItem(task) {
  const card = el("article", `task p${task.priority}`);
  const meta = el("div", "task-meta");
  meta.append(el("span", "chip", task.priority_display));
  if (task.due_date) meta.append(el("span", "chip", dateText(task.due_date, false)));
  const avatar = el("span", "avatar", task.assignee ? task.assignee[0].toUpperCase() : "?");
  avatar.title = task.assignee || "Ijrochi yo'q";
  meta.append(avatar);
  card.append(el("p", "task-project", task.project_title), el("h3", "", task.title), meta);
  return card;
}

// Vazifalar holatiga qarab uch ustunga taqsimlanadi
function renderList(box, tasks) {
  box.replaceChildren(...COLUMNS.map(([status, label]) => {
    const column = el("section", `column ${status}`);
    const items = tasks.filter((task) => task.status === status);
    const heading = el("h2", "", label);
    heading.prepend(el("span", "dot"));
    heading.append(el("span", "count", items.length));
    column.append(heading, ...items.map(renderItem));
    return column;
  }));
}
