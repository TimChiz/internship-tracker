/**
 * Runs in the browser on the Add and Edit forms. It adds https:// to a web
 * address that has no scheme, so the browser accepts it as a URL.
 */

// Detects a scheme already at the start of a URL, such as https: or mailto:.
// ^ means "start"; [a-z] requires a first letter; [a-z0-9+.-]* allows more
// scheme characters; : marks the end of the scheme; i ignores letter case.
const APPLICATION_URL_SCHEME = /^[a-z][a-z0-9+.-]*:/i;
// Detects a complete domain without a scheme, such as example.com/jobs.
// www. is optional; the domain must end in at least two letters. A port,
// path, query, or fragment may follow. ^ and $ require the whole value to match;
// i means uppercase and lowercase letters are treated the same.
const BARE_APPLICATION_URL =
  /^(?:www\.)?(?:[a-z0-9-]+\.)+[a-z]{2,}(?::\d+)?(?:[/?#]\S*)?$/i;

/**
 * Add https:// to a pasted application URL when it has no scheme.
 * @param {ClipboardEvent} event - The paste event from the URL input.
 */
function normalizePastedApplicationUrl(event) {
  // Read the pasted text and remove spaces from its beginning and end.
  const pasted = event.clipboardData.getData("text").trim();
  // Leave an empty value or a URL that already has a scheme unchanged.
  if (!pasted || APPLICATION_URL_SCHEME.test(pasted)) {
    return;
  }

  // Stop the browser's normal paste so the corrected URL can be inserted instead.
  event.preventDefault();
  // currentTarget is the URL field where the paste happened.
  const input = event.currentTarget;
  // Remember the selected text so pasting replaces it, rather than the whole field.
  const start = input.selectionStart;
  const end = input.selectionEnd;
  // Insert the prefix and pasted link; put the cursor after the inserted text.
  input.setRangeText(`https://${pasted}`, start, end, "end");
}

/**
 * Add https:// when typed input becomes a complete scheme-less domain URL.
 * This runs before the browser validates the input[type="url"] field.
 * @param {Event} event - An input event from a URL field.
 */
function normalizeTypedApplicationUrl(event) {
  // The field that changed is the URL input that raised this event.
  const input = event.currentTarget;
  // Wait until the value looks like a complete bare domain; don't alter partial
  // text while the user is still typing. Also avoid adding a second scheme.
  if (
    BARE_APPLICATION_URL.test(input.value) &&
    !APPLICATION_URL_SCHEME.test(input.value)
  ) {
    // Insert at the start of the field and preserve the cursor's position.
    input.setRangeText("https://", 0, 0, "preserve");
  }
}

// Find every URL input on the page (the shared Add and Edit forms use this type).
for (const input of document.querySelectorAll('input[type="url"]')) {
  // Run the appropriate handler when the user pastes or types into the field.
  input.addEventListener("paste", normalizePastedApplicationUrl);
  input.addEventListener("input", normalizeTypedApplicationUrl);
}
