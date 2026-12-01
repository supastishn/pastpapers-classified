const PAPACAMBRIDGE_UPLOAD_BASE = "https://pastpapers.papacambridge.com/directories/CAIE/CAIE-pastpapers/upload/";
const PAPACAMBRIDGE_DOWNLOAD_BASE = "https://pastpapers.papacambridge.com/download_file.php?files=";
const HISTORY_STORAGE_KEY = "caie_paper_opener_history_v1";
const MAX_HISTORY_ITEMS = 8;
const SESSION_DETAILS = {
  m: { code: "m", label: "Feb / Mar (F/M)" },
  s: { code: "s", label: "May / June (M/J)" },
  w: { code: "w", label: "Oct / Nov (O/N)" },
};
const DOC_TYPE_LABELS = {
  qp: "Question Paper",
  ms: "Mark Scheme",
  in: "Insert",
  er: "Examiner Report",
};
const paperForm = document.getElementById("paperForm");
const paperInput = document.getElementById("paperInput");
const prefixQCheckbox = document.getElementById("prefixQCheckbox");
const statusBanner = document.getElementById("statusBanner");
const previewCard = document.getElementById("previewCard");
const filenameBadge = document.getElementById("filenameBadge");
const detailSubject = document.getElementById("detailSubject");
const detailPaper = document.getElementById("detailPaper");
const detailSession = document.getElementById("detailSession");
const detailYear = document.getElementById("detailYear");
const detailDocType = document.getElementById("detailDocType");
const detailSearch = document.getElementById("detailSearch");
const directPdfLink = document.getElementById("directPdfLink");
const openPdfBtn = document.getElementById("openPdfBtn");
const openMsBtn = document.getElementById("openMsBtn");
const downloadLinkBtn = document.getElementById("downloadLinkBtn");
const copySearchBtn = document.getElementById("copySearchBtn");
const searchHint = document.getElementById("searchHint");
const searchHintTerm = document.getElementById("searchHintTerm");
const searchHintTermFallback = document.getElementById("searchHintTermFallback");
const historyCard = document.getElementById("historyCard");
const historyList = document.getElementById("historyList");
const clearHistoryBtn = document.getElementById("clearHistoryBtn");
function mapSessionToken(rawSession) {
  const normalized = rawSession.toLowerCase().replace(/[^a-z]/g, "");
  if (normalized === "mj" || normalized === "s" || normalized === "may" || normalized === "jun" || normalized === "june" || normalized === "mayjune") {
    return "s";
  }
  if (normalized === "on" || normalized === "w" || normalized === "oct" || normalized === "nov" || normalized === "november" || normalized === "octnov") {
    return "w";
  }
  if (normalized === "fm" || normalized === "m" || normalized === "feb" || normalized === "mar" || normalized === "march" || normalized === "febmar") {
    return "m";
  }
  return null;
}
function normalizeTwoDigitYear(rawYear) {
  const digits = rawYear.trim();
  if (/^\d{4}$/.test(digits)) {
    return digits.slice(2);
  }
  if (/^\d{2}$/.test(digits)) {
    return digits;
  }
  return null;
}
function parseQuestionNumber(rawQuestionSection) {
  if (!rawQuestionSection) {
    return null;
  }
  const cleaned = rawQuestionSection.trim().replace(/^[,;:\-\s]+/, "");
  if (!cleaned) {
    return null;
  }
  const match = cleaned.match(/^(?:question\s*|q\s*)?(\d{1,3})(?:\s*(?:\([a-z0-9]+\)|[a-z]+|\.[a-z0-9]+))*$/i);
  if (!match) {
    return { error: `Could not parse question part "${cleaned}". Use formats like Q2(b), Q2, or 2.` };
  }
  return {
    raw: cleaned,
    questionNumber: match[1],
  };
}
function parsePaperReference(rawInput, selectedDocType) {
  const trimmed = rawInput.trim();
  if (!trimmed) {
    return null;
  }
  const slashPattern = /^(\d{4})\s*\/\s*(\d{1,2})\s*\/\s*(f\s*\/\s*m|m\s*\/\s*j|o\s*\/\s*n|fm|mj|on|feb\/mar|may\/june|oct\/nov|[msw])\s*\/\s*(\d{2}|\d{4})(?:[\s,;:-]+(.+))?$/i;
  const slashMatch = trimmed.match(slashPattern);
  if (slashMatch) {
    const subjectCode = slashMatch[1];
    const paperCode = slashMatch[2];
    const sessionCode = mapSessionToken(slashMatch[3]);
    const yearTwoDigit = normalizeTwoDigitYear(slashMatch[4]);
    const questionInfo = parseQuestionNumber(slashMatch[5] || "");
    if (!sessionCode || !yearTwoDigit) {
      return { error: "Unrecognized exam session or year. Expected M/J, O/N, or F/M followed by a 2-digit year like 23." };
    }
    if (questionInfo && questionInfo.error) {
      return { error: questionInfo.error };
    }
    return {
      subjectCode,
      paperCode,
      sessionCode,
      yearTwoDigit,
      docType: selectedDocType,
      questionNumber: questionInfo ? questionInfo.questionNumber : null,
      rawQuestion: questionInfo ? questionInfo.raw : null,
      normalizedReference: `${subjectCode}/${paperCode}/${slashMatch[3].replace(/\s+/g, "").toUpperCase()}/${yearTwoDigit}${questionInfo ? ` Q${questionInfo.questionNumber}` : ""}`,
    };
  }
  const filenamePattern = /^(\d{4})_([msw])(\d{2})_([a-z]{2})_(\d{1,2})(?:\.pdf)?(?:[\s,;:-]+(.+))?$/i;
  const filenameMatch = trimmed.match(filenamePattern);
  if (filenameMatch) {
    const questionInfo = parseQuestionNumber(filenameMatch[6] || "");
    if (questionInfo && questionInfo.error) {
      return { error: questionInfo.error };
    }
    const parsedDocType = DOC_TYPE_LABELS[filenameMatch[4].toLowerCase()] ? filenameMatch[4].toLowerCase() : selectedDocType;
    return {
      subjectCode: filenameMatch[1],
      paperCode: filenameMatch[5],
      sessionCode: filenameMatch[2].toLowerCase(),
      yearTwoDigit: filenameMatch[3],
      docType: parsedDocType,
      questionNumber: questionInfo ? questionInfo.questionNumber : null,
      rawQuestion: questionInfo ? questionInfo.raw : null,
      normalizedReference: trimmed,
    };
  }
  return {
    error: "Invalid format. Try e.g. 0610/61/M/J/23 Q2(b) or 0610/61/M/J/23.",
  };
}
function getSelectedDocType() {
  const checked = document.querySelector('input[name="docType"]:checked');
  return checked ? checked.value : "qp";
}
function buildSearchTerm(questionNumber, useQPrefix) {
  if (!questionNumber) {
    return null;
  }
  return useQPrefix ? `Q${questionNumber}` : questionNumber;
}
function buildPaperUrls(parsed, overrideDocType) {
  const docType = overrideDocType || parsed.docType;
  const filename = `${parsed.subjectCode}_${parsed.sessionCode}${parsed.yearTwoDigit}_${docType}_${parsed.paperCode}.pdf`;
  const basePdfUrl = `${PAPACAMBRIDGE_UPLOAD_BASE}${filename}`;
  const searchTerm = buildSearchTerm(parsed.questionNumber, prefixQCheckbox.checked);
  const viewerPdfUrl = searchTerm ? `${basePdfUrl}#search=${encodeURIComponent(searchTerm)}` : basePdfUrl;
  const downloadUrl = `${PAPACAMBRIDGE_DOWNLOAD_BASE}${encodeURIComponent(basePdfUrl)}`;
  return {
    filename,
    basePdfUrl,
    viewerPdfUrl,
    downloadUrl,
    searchTerm,
    docType,
  };
}
function showStatus(message, kind, fallbackHref) {
  statusBanner.textContent = "";
  statusBanner.className = `status-banner ${kind}`;
  const textSpan = document.createElement("span");
  textSpan.textContent = message;
  statusBanner.appendChild(textSpan);
  if (fallbackHref) {
    statusBanner.appendChild(document.createTextNode(" "));
    const link = document.createElement("a");
    link.href = fallbackHref;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = "Click here to open the PDF directly";
    statusBanner.appendChild(link);
    statusBanner.appendChild(document.createTextNode("."));
  }
}
function hideStatus() {
  statusBanner.textContent = "";
  statusBanner.className = "status-banner hidden";
}
function renderPreview(parsed) {
  if (!parsed || parsed.error) {
    previewCard.classList.add("hidden");
    return null;
  }
  const primaryUrls = buildPaperUrls(parsed);
  const markSchemeUrls = buildPaperUrls(parsed, "ms");
  filenameBadge.textContent = primaryUrls.filename;
  detailSubject.textContent = parsed.subjectCode;
  detailPaper.textContent = parsed.paperCode;
  detailSession.textContent = SESSION_DETAILS[parsed.sessionCode].label;
  detailYear.textContent = `20${parsed.yearTwoDigit}`;
  detailDocType.textContent = `${DOC_TYPE_LABELS[primaryUrls.docType] || primaryUrls.docType.toUpperCase()} (${primaryUrls.docType})`;
  if (primaryUrls.searchTerm) {
    const ignoredSuffix = parsed.rawQuestion && parsed.rawQuestion.toLowerCase() !== `q${parsed.questionNumber}` && parsed.rawQuestion !== parsed.questionNumber
      ? ` (from ${parsed.rawQuestion})`
      : "";
    detailSearch.textContent = `${primaryUrls.searchTerm}${ignoredSuffix}`;
    copySearchBtn.textContent = `Copy "${primaryUrls.searchTerm}"`;
    copySearchBtn.dataset.term = primaryUrls.searchTerm;
    copySearchBtn.classList.remove("hidden");
    searchHintTerm.textContent = primaryUrls.searchTerm;
    searchHintTermFallback.textContent = primaryUrls.searchTerm;
    searchHint.classList.remove("hidden");
  } else {
    detailSearch.textContent = "None";
    copySearchBtn.classList.add("hidden");
    searchHint.classList.add("hidden");
  }
  directPdfLink.href = primaryUrls.viewerPdfUrl;
  directPdfLink.textContent = primaryUrls.viewerPdfUrl;
  openPdfBtn.href = primaryUrls.viewerPdfUrl;
  openMsBtn.href = markSchemeUrls.viewerPdfUrl;
  downloadLinkBtn.href = primaryUrls.downloadUrl;
  previewCard.classList.remove("hidden");
  return primaryUrls;
}
function loadHistory() {
  try {
    const raw = localStorage.getItem(HISTORY_STORAGE_KEY);
    if (!raw) {
      return [];
    }
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}
function saveHistoryItem(entryText) {
  const trimmed = entryText.trim();
  if (!trimmed) {
    return;
  }
  try {
    const existing = loadHistory().filter((item) => item.toLowerCase() !== trimmed.toLowerCase());
    const updated = [trimmed, ...existing].slice(0, MAX_HISTORY_ITEMS);
    localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(updated));
    renderHistory();
  } catch {
    return;
  }
}
function renderHistory() {
  const items = loadHistory();
  historyList.textContent = "";
  if (items.length === 0) {
    historyCard.classList.add("hidden");
    return;
  }
  for (const item of items) {
    const listItem = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.className = "history-chip";
    button.textContent = item;
    button.addEventListener("click", () => {
      paperInput.value = item;
      updatePreviewFromInput();
      openCurrentPaper();
    });
    listItem.appendChild(button);
    historyList.appendChild(listItem);
  }
  historyCard.classList.remove("hidden");
}
function updatePreviewFromInput() {
  const raw = paperInput.value;
  if (!raw.trim()) {
    hideStatus();
    previewCard.classList.add("hidden");
    return null;
  }
  const parsed = parsePaperReference(raw, getSelectedDocType());
  if (!parsed || parsed.error) {
    previewCard.classList.add("hidden");
    return parsed;
  }
  hideStatus();
  return renderPreview(parsed);
}
function openCurrentPaper() {
  const raw = paperInput.value;
  const parsed = parsePaperReference(raw, getSelectedDocType());
  if (!parsed) {
    showStatus("Please enter a paper code such as 0610/61/M/J/23 Q2(b).", "error");
    paperInput.focus();
    return;
  }
  if (parsed.error) {
    showStatus(parsed.error, "error");
    paperInput.focus();
    return;
  }
  const urls = renderPreview(parsed);
  saveHistoryItem(raw);
  const openedWindow = window.open(urls.viewerPdfUrl, "_blank", "noopener");
  if (!openedWindow) {
    showStatus("Your browser blocked the new tab popup.", "warning", urls.viewerPdfUrl);
    return;
  }
  const searchNote = urls.searchTerm ? ` with search "${urls.searchTerm}"` : "";
  showStatus(`Opened ${urls.filename} on PapaCambridge${searchNote}.`, "success");
}
paperForm.addEventListener("submit", (event) => {
  event.preventDefault();
  openCurrentPaper();
});
paperInput.addEventListener("input", () => {
  updatePreviewFromInput();
});
prefixQCheckbox.addEventListener("change", () => {
  updatePreviewFromInput();
});
document.querySelectorAll('input[name="docType"]').forEach((radio) => {
  radio.addEventListener("change", () => {
    updatePreviewFromInput();
  });
});
document.querySelectorAll(".example-chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    paperInput.value = chip.dataset.example || "";
    updatePreviewFromInput();
    paperInput.focus();
  });
});
copySearchBtn.addEventListener("click", async () => {
  const term = copySearchBtn.dataset.term || "";
  if (!term) {
    return;
  }
  try {
    await navigator.clipboard.writeText(term);
    copySearchBtn.textContent = `Copied "${term}"`;
    setTimeout(() => {
      if (copySearchBtn.dataset.term === term) {
        copySearchBtn.textContent = `Copy "${term}"`;
      }
    }, 1500);
  } catch {
    showStatus(`Could not access clipboard automatically. Search term is: ${term}`, "warning");
  }
});
clearHistoryBtn.addEventListener("click", () => {
  try {
    localStorage.removeItem(HISTORY_STORAGE_KEY);
  } catch {
    return;
  }
  renderHistory();
});
renderHistory();