const validId = /^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/;
const pages =
  "missions overview attention response agents agent-runs policies capabilities execution-grants agent-trace health integrations deployments graph approvals shadow-review evidence activity projects settings team".split(
    " ",
  );
export const tabs = [
  "overview",
  "investigation",
  "delivery",
  "records",
  "evidence",
  "timeline",
];
export const section = ["overview", "missions", "attention", "shadow-review"];
export function locationFor(
  me,
  page,
  filters,
  mission,
  view = "overview",
  slot = 1,
  anchor = "",
) {
  const p = new URLSearchParams({
    page,
    scope: me.scope.environment,
    order: filters.order,
  });
  if (filters.stage) p.set("stage", filters.stage);
  if (mission) {
    p.set("mission", mission);
    p.set("view", view);
    p.set("item", String(slot));
  }
  if (anchor && validId.test(anchor)) p.set("anchor", anchor);
  return "#" + p;
}
export function readRoute(me) {
  const p = new URLSearchParams(location.hash.slice(1));
  const page = p.get("page") || "missions",
    mission = p.get("mission"),
    view = p.get("view") || "overview",
    slot = p.get("item") || "1",
    anchor = p.get("anchor") || "";
  if (
    (p.has("scope") && p.get("scope") !== me.scope.environment) ||
    !pages.includes(page) ||
    !tabs.includes(view) ||
    !/^[1-5]$/.test(slot) ||
    (anchor && !validId.test(anchor)) ||
    (p.has("mission") && (!validId.test(mission) || !section.includes(page))) ||
    (!mission && (p.has("item") || p.has("view")))
  )
    throw Error("This link is unavailable in the selected environment.");
  return { page, mission, view, slot: Number(slot), anchor };
}
