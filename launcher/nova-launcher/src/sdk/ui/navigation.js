import { getFocusableElements, getFocusedElement, setFocus } from "./focus.js";

const DIRECTIONS = ["UP", "DOWN", "LEFT", "RIGHT"];

export function navigate(direction, root = document) {
  if (!DIRECTIONS.includes(direction)) return false;

  const elements = getFocusableElements(root);

  if (elements.length === 0) return false;

  const current = getFocusedElement(root);

  if (!current || !elements.includes(current)) {
    return setFocus(elements[0], root);
  }

  const currentRect = current.getBoundingClientRect();
  const currentX = currentRect.left + currentRect.width / 2;
  const currentY = currentRect.top + currentRect.height / 2;

  let bestElement = null;
  let bestScore = Infinity;

  for (const candidate of elements) {
    if (candidate === current) continue;

    const rect = candidate.getBoundingClientRect();
    const x = rect.left + rect.width / 2;
    const y = rect.top + rect.height / 2;

    const dx = x - currentX;
    const dy = y - currentY;

    let primary;
    let secondary;

    switch (direction) {
      case "UP":
        primary = -dy;
        secondary = Math.abs(dx);
        break;
      case "DOWN":
        primary = dy;
        secondary = Math.abs(dx);
        break;
      case "LEFT":
        primary = -dx;
        secondary = Math.abs(dy);
        break;
      case "RIGHT":
        primary = dx;
        secondary = Math.abs(dy);
        break;
    }

    if (primary <= 0) continue;

    const vertical = direction === "UP" || direction === "DOWN";
    const gap = Math.max(0, vertical
      ? Math.max(rect.left - currentRect.right, currentRect.left - rect.right)
      : Math.max(rect.top - currentRect.bottom, currentRect.top - rect.bottom));
    const score = primary + gap * 2 + secondary * 0.1;

    if (score < bestScore) {
      bestScore = score;
      bestElement = candidate;
    }
  }

  return bestElement ? setFocus(bestElement, root) : false;
}
