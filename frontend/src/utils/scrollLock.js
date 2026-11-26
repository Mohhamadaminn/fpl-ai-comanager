// Locks the page scroll while a modal is open, and gives it back exactly as it was.
//
// - Counted: if two dialogs are ever open together, the page unlocks only when the last one closes
//   (the old per-modal code restored whatever the other modal had saved, which could leave the page stuck).
// - The width of the vanishing scrollbar is added back as padding, so the page does not jump sideways
//   when the dialog opens or closes.
let locks = 0;
let saved = null;

export function lockScroll() {
  if (locks === 0) {
    const gap = window.innerWidth - document.documentElement.clientWidth;
    saved = {
      overflow: document.body.style.overflow,
      paddingRight: document.body.style.paddingRight,
    };
    document.body.style.overflow = "hidden";
    if (gap > 0) document.body.style.paddingRight = `${gap}px`;
  }
  locks += 1;

  let released = false;
  return () => {
    if (released) return;
    released = true;
    locks -= 1;
    if (locks === 0 && saved) {
      document.body.style.overflow = saved.overflow;
      document.body.style.paddingRight = saved.paddingRight;
      saved = null;
    }
  };
}
