/**
 * Normalizes pasted application links before native URL-input validation.
 */

/**
 * Add https:// to a pasted application URL when it has no scheme.
 * The paste handler runs before the browser validates the input[type="url"] field.
 * @param {ClipboardEvent} event - The paste event from the URL input.
 */
function normalizePastedApplicationUrl(event) {
  const pasted = event.clipboardData.getData("text").trim();
  if (!pasted || /^[a-z][a-z0-9+.-]*:/i.test(pasted)) {
    return;
  }

  event.preventDefault();
  const input = event.currentTarget;
  const start = input.selectionStart;
  const end = input.selectionEnd;
  input.setRangeText(`https://${pasted}`, start, end, "end");
}

// Attach the paste handler to each URL field on the shared Add and Edit forms.
for (const input of document.querySelectorAll('input[type="url"]')) {
  input.addEventListener("paste", normalizePastedApplicationUrl);
}
