import type { QueueItem } from "../api/events";

/** "Run" is allowed only with the full 4/4 safety checklist, an approved program and an idle robot. */
export function canRun(checks: boolean[], item: QueueItem | undefined, robotBusy: boolean): boolean {
  return (
    checks.length === 4 &&
    checks.every(Boolean) &&
    !!item &&
    ["approved", "done", "failed", "cancelled"].includes(item.status) &&
    !robotBusy
  );
}

export const canApprove = (item?: QueueItem) => item?.status === "pending";
export const canReject = (item?: QueueItem) => item?.status === "pending" || item?.status === "approved";
