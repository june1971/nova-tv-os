const FOCUSABLE_SELECTOR = [
  "[data-nova-focusable]",
  "button:not([disabled])",
  "a[href]",
  "input:not([disabled])",
  "select:not([disabled])",
  "textarea:not([disabled])",
  "[tabindex]:not([tabindex='-1'])"
].join(",");

function getElement(target, root) {
  if (typeof target !== "string") return target;

  return root.getElementById?.(target)
    || root.querySelector?.(`[data-nova-id="${target}"]`)
    || null;
}

export function getFocusableElements(root = document) {
  return Array.from(root.querySelectorAll(FOCUSABLE_SELECTOR))
    .filter(element => {
      return element.getAttribute("aria-disabled") !== "true"
        && element.getClientRects().length > 0;
    });
}

export function setFocus(target, root = document) {
  const element = getElement(target, root);

  if (!element || element.disabled) return false;

  if (element.tabIndex < 0) {
    element.tabIndex = 0;
  }

  element.focus({ preventScroll: true });
  return document.activeElement === element;
}

export function getFocusedElement(root = document) {
  const element = root.activeElement || document.activeElement;

  return element && element !== root.body ? element : null;
}

export function clearFocus(root = document) {
  const element = getFocusedElement(root);

  if (element && typeof element.blur === "function") {
    element.blur();
  }
}
