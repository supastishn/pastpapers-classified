const PAPACAMBRIDGE_UPLOAD_BASE = "https://pastpapers.papacambridge.com/directories/CAIE/CAIE-pastpapers/upload/";
const PAPACAMBRIDGE_DOWNLOAD_BASE = "https://pastpapers.papacambridge.com/download_file.php?files=";
const HISTORY_STORAGE_KEY = "caie_paper_opener_history_v1";
const CLICKED_QUESTIONS_STORAGE_KEY = "caie_clicked_questions_v1";
const MAX_HISTORY_ITEMS = 8;
const physicsPaperSources = new Map();
const paperAliases = new Map();
const ictPaperSources = new Map();
const DEFAULT_SUBJECTS = ["BIO", "PHYS", "CHEM", "BUS", "ISL", "MATH", "ICT"];
const SUBJECT_DISPLAY_LABELS = {
  BIO: "BIO (0610)",
  PHYS: "PHYS (4PH1)",
  CHEM: "CHEM (0620)",
  BUS: "Business (0450)",
  ISL: "Islamiyat (0493)",
  MATH: "Maths (0580)",
  ICT: "ICT (0417)",
};
const PROBE_PAPER_NAMES = ["paper1", "paper2", "paper3", "paper4", "paper5", "paper6"];
const MAX_CHAPTER_PROBE = 40;
const PROBE_BATCH_SIZE = 5;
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
const classifiedStatusBadge = document.getElementById("classifiedStatusBadge");
const localFolderInput = document.getElementById("localFolderInput");
const refreshClassifiedBtn = document.getElementById("refreshClassifiedBtn");
const subjectRadioGroup = document.getElementById("subjectRadioGroup");
const directOpenForm = document.getElementById("directOpenForm");
const directSubjectInput = document.getElementById("directSubjectInput");
const subjectOptionsList = document.getElementById("subjectOptionsList");
const directPaperSelect = document.getElementById("directPaperSelect");
const directChapterInput = document.getElementById("directChapterInput");
const paperSelectorSection = document.getElementById("paperSelectorSection");
const paperChips = document.getElementById("paperChips");
const chapterSelectorSection = document.getElementById("chapterSelectorSection");
const chapterChips = document.getElementById("chapterChips");
const classifiedMessage = document.getElementById("classifiedMessage");
const chapterQuestionsPanel = document.getElementById("chapterQuestionsPanel");
const chapterQuestionsTitle = document.getElementById("chapterQuestionsTitle");
const chapterQuestionsCount = document.getElementById("chapterQuestionsCount");
const chapterClickedCount = document.getElementById("chapterClickedCount");
const questionFilterInput = document.getElementById("questionFilterInput");
const clearClickedBtn = document.getElementById("clearClickedBtn");
const chapterQuestionsList = document.getElementById("chapterQuestionsList");
const pdfReader = document.getElementById("pdfReader");
const pdfReaderTitle = document.getElementById("pdfReaderTitle");
const pdfReaderFrame = document.getElementById("pdfReaderFrame");
const pdfReaderOpenLink = document.getElementById("pdfReaderOpenLink");
const closePdfReaderBtn = document.getElementById("closePdfReaderBtn");
let pdfReaderReturnFocus = null;
function openPdfReader(url, title) {
  pdfReaderReturnFocus = document.activeElement;
  pdfReaderTitle.textContent = title || "Past Paper";
  pdfReaderOpenLink.href = url;
  pdfReaderFrame.src = url;
  if (!pdfReader.open) pdfReader.showModal();
  document.body.classList.add("pdf-reader-open");
  closePdfReaderBtn.focus();
}
function closePdfReader() {
  if (!pdfReader.open) return;
  pdfReader.close();
  document.body.classList.remove("pdf-reader-open");
  pdfReaderFrame.src = "about:blank";
  if (pdfReaderReturnFocus instanceof HTMLElement) pdfReaderReturnFocus.focus();
}
closePdfReaderBtn.addEventListener("click", closePdfReader);
pdfReader.addEventListener("click", (event) => {
  if (event.target === pdfReader) closePdfReader();
});
pdfReader.addEventListener("cancel", (event) => {
  event.preventDefault();
  closePdfReader();
});
function loadClickedQuestions() {
  try {
    const raw = localStorage.getItem(CLICKED_QUESTIONS_STORAGE_KEY);
    if (!raw) {
      return new Set();
    }
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? new Set(parsed) : new Set();
  } catch {
    return new Set();
  }
}
function saveClickedQuestions(clickedSet) {
  try {
    localStorage.setItem(CLICKED_QUESTIONS_STORAGE_KEY, JSON.stringify(Array.from(clickedSet)));
  } catch {
    return;
  }
}
const classifiedState = {
  subjects: [...DEFAULT_SUBJECTS],
  selectedSubject: "BIO",
  selectedPaper: null,
  selectedChapterId: null,
  usingLocalFiles: false,
  subjectCache: new Map(),
  chapterTextCache: new Map(),
  activeLines: [],
  activeRows: [],
  clickedQuestions: loadClickedQuestions(),
};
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
  const match = cleaned.match(/^(?:question\s*|q\s*)?(\d{1,3})(?:(?:\s*[-–]\s*)?(?:\([a-z0-9]+\)|\.[a-z0-9]+)|[a-z]{1,4})*$/i);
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
  const physicsMatch = trimmed.match(/^(4PH1)\s*\/\s*([12]PR?)\s*\/\s*(M\s*\/\s*J|O\s*\/\s*N|F\s*\/\s*M|JAN|JUN|NOV)\s*\/\s*(\d{2}|\d{4})(?:[\s,;:-]+(.+))?$/i);
  if (physicsMatch) {
    const questionInfo = parseQuestionNumber(physicsMatch[5] || "");
    if (questionInfo && questionInfo.error) return { error: questionInfo.error };
    const sessionToken = physicsMatch[3].replace(/\s+/g, "").toUpperCase();
    const sessionCode = ["JAN", "F/M"].includes(sessionToken) ? "jan" : ["JUN", "M/J"].includes(sessionToken) ? "jun" : "nov";
    const yearTwoDigit = normalizeTwoDigitYear(physicsMatch[4]);
    const paperCode = physicsMatch[2].toUpperCase();
    const canonicalSession = { jan: "JAN", jun: "M/J", nov: "O/N" }[sessionCode];
    return {
      board: "edexcel", subjectCode: "4PH1", paperCode, sessionCode, yearTwoDigit,
      docType: selectedDocType, questionNumber: questionInfo ? questionInfo.questionNumber : null,
      rawQuestion: questionInfo ? questionInfo.raw : null,
      normalizedReference: `4PH1/${paperCode}/${canonicalSession}/${yearTwoDigit}${questionInfo ? ` Q${questionInfo.questionNumber}` : ""}`,
    };
  }
  const slashPattern = /^(\d{4})\s*\/\s*(\d{1,2})\s*\/\s*(f\s*\/\s*m|m\s*\/\s*j|o\s*\/\s*n|fm|mj|on|feb\/mar|may\/june|oct\/nov|[msw])\s*\/\s*(\d{2}|\d{4})(?:[\s,;:-]+(.+))?$/i;
  const slashMatch = trimmed.match(slashPattern);
  if (slashMatch) {
    const subjectCode = slashMatch[1];
    const paperCode = slashMatch[2];
    const sessionCode = mapSessionToken(slashMatch[3]);
    const yearTwoDigit = normalizeTwoDigitYear(slashMatch[4]);
    // Older bundled papers include a variant marker before Q. The CSV page
    // selects the variant inside the shared PDF.
    const questionInfo = parseQuestionNumber((slashMatch[5] || "").replace(/^\(v[12]\)\s+(?=Q\d)/i, ""));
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
function buildChapterPdfUrl(basePdfUrl, question, page) {
  const validPage = Number.isInteger(page) && page > 0;
  return validPage ? `${basePdfUrl}#page=${page}` : `${basePdfUrl}#search=${encodeURIComponent(question)}`;
}
function parseChapterText(rawText) {
  return rawText
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter((line) => line && !/^Chapter\s+\d+\s*:/i.test(line))
    .map((reference) => ({ reference, page: null }));
}
function parseChapterCsv(csvText) {
  const records = [];
  let fields = [];
  let field = "";
  let quoted = false;
  for (let index = 0; index < csvText.length; index += 1) {
    const char = csvText[index];
    if (quoted) {
      if (char === '"' && csvText[index + 1] === '"') {
        field += '"';
        index += 1;
      } else if (char === '"') {
        quoted = false;
      } else {
        field += char;
      }
    } else if (char === '"') {
      if (field) throw new Error("Unexpected quote in CSV field");
      quoted = true;
    } else if (char === ",") {
      fields.push(field);
      field = "";
    } else if (char === "\n" || char === "\r") {
      if (char === "\r" && csvText[index + 1] === "\n") index += 1;
      fields.push(field);
      if (fields.some((value) => value !== "") || records.length === 0) records.push(fields);
      fields = [];
      field = "";
    } else {
      field += char;
    }
  }
  if (quoted) throw new Error("Unclosed quoted CSV field");
  fields.push(field);
  if (fields.some((value) => value !== "") || records.length === 0) records.push(fields);
  if (records[0].length !== 2 || records[0][0].replace(/^\uFEFF/, "") !== "question" || records[0][1] !== "page") {
    throw new Error('CSV header must be "question,page"');
  }
  return records.slice(1).map((row) => {
    if (row.length !== 2 || !row[0]) throw new Error("CSV rows must contain a question and page cell");
    if (row[1] !== "" && !/^[1-9]\d*$/.test(row[1])) throw new Error(`Invalid page value "${row[1]}"`);
    return { reference: row[0], page: row[1] === "" ? null : Number(row[1]) };
  });
}
function validateChapterCsv(csvText, textRows) {
  const csvRows = parseChapterCsv(csvText);
  if (csvRows.length !== textRows.length || csvRows.some((row, index) => row.reference !== textRows[index].reference)) {
    throw new Error("CSV question sequence does not match the chapter text");
  }
  return csvRows;
}
function buildPaperUrls(parsed, overrideDocType, page) {
  const docType = overrideDocType || parsed.docType;
  if (parsed.board === "edexcel") {
    const sessionLabel = { jan: "JAN", jun: "M/J", nov: "O/N" }[parsed.sessionCode];
    const key = `4PH1/${parsed.paperCode}/${sessionLabel}/${parsed.yearTwoDigit}`;
    const source = physicsPaperSources.get(key);
    const sourcePath = typeof source === "string" ? source : source && (source.pdf || source.path || source.url);
    const filename = `4ph1-${parsed.paperCode.toLowerCase()}-${docType === "ms" ? "rms" : "que"}-20${parsed.yearTwoDigit}-${parsed.sessionCode}.pdf`;
    const searchTerm = buildSearchTerm(parsed.questionNumber, prefixQCheckbox.checked);
    const basePdfUrl = docType === "qp" && sourcePath
      ? sourcePath
      : `https://www.physicsandmathstutor.com/past-papers/gcse-physics/edexcel-igcse-paper-${parsed.paperCode[0]}/`;
    return { filename: sourcePath ? sourcePath.split("/").pop() : filename, basePdfUrl,
      viewerPdfUrl: page && sourcePath && docType === "qp"
        ? buildChapterPdfUrl(basePdfUrl, searchTerm || parsed.rawQuestion || `Q${parsed.questionNumber}`, page)
        : searchTerm && sourcePath && docType === "qp" ? `${basePdfUrl}#search=${encodeURIComponent(searchTerm)}` : basePdfUrl,
      downloadUrl: basePdfUrl, searchTerm, docType };
  }
  const requested = `${parsed.subjectCode}_${parsed.sessionCode}${parsed.yearTwoDigit}_${docType}_${parsed.paperCode}.pdf`;
  const ictSession = { m: "F/M", s: "M/J", w: "O/N" }[parsed.sessionCode];
  const ictSource = parsed.subjectCode === "0417" && docType === "qp"
    ? ictPaperSources.get(`0417/${parsed.paperCode}/${ictSession}/${parsed.yearTwoDigit}`) : null;
  const localPdf = ictSource && ictSource.pdf;
  const filename = localPdf ? localPdf.split("/").pop() : paperAliases.get(requested) || requested;
  const basePdfUrl = localPdf || `${PAPACAMBRIDGE_UPLOAD_BASE}${filename}`;
  const searchTerm = buildSearchTerm(parsed.questionNumber, prefixQCheckbox.checked);
  const viewerPdfUrl = page && docType === "qp"
    ? buildChapterPdfUrl(basePdfUrl, searchTerm || parsed.rawQuestion || `Q${parsed.questionNumber}`, page)
    : searchTerm ? `${basePdfUrl}#search=${encodeURIComponent(searchTerm)}` : basePdfUrl;
  const downloadUrl = localPdf || `${PAPACAMBRIDGE_DOWNLOAD_BASE}${encodeURIComponent(basePdfUrl)}`;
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
  detailSession.textContent = parsed.board === "edexcel"
    ? { jan: "January", jun: "May / June", nov: "October / November" }[parsed.sessionCode]
    : SESSION_DETAILS[parsed.sessionCode].label;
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
  openPdfReader(urls.viewerPdfUrl, urls.filename);
  const searchNote = urls.searchTerm ? ` with search "${urls.searchTerm}"` : "";
  showStatus(`Opened ${urls.filename} in the in-page reader${searchNote}.`, "success");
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
function naturalCompare(a, b) {
  return a.localeCompare(b, undefined, { numeric: true, sensitivity: "base" });
}
function isIgnoredTxtFilename(filename) {
  return /ms|qp/i.test(filename);
}
function formatPaperLabel(paperName) {
  const match = paperName.match(/^paper[-_ ]*(\d+)$/i);
  if (match) {
    return `Paper ${match[1]}`;
  }
  return paperName;
}
function formatChapterLabel(filename) {
  const stem = filename.replace(/\.txt$/i, "");
  const match = stem.match(/^chapter[-_ ]*(\d+)$/i);
  if (match) {
    return `Chapter ${match[1]}`;
  }
  return stem;
}
function extractPaperNumber(paperName) {
  const match = paperName.match(/^paper[-_ ]*(\d+)$/i);
  return match ? match[1] : null;
}
function normalizeDirectPaperName(rawPaper) {
  const cleaned = rawPaper.trim();
  if (/^\d+$/.test(cleaned)) {
    return `paper${cleaned}`;
  }
  return cleaned;
}
function normalizeDirectChapterFilename(rawChapter) {
  const cleaned = rawChapter.trim();
  if (/^\d+$/.test(cleaned)) {
    return `chapter${cleaned}.txt`;
  }
  if (/\.txt$/i.test(cleaned)) {
    return cleaned;
  }
  return `${cleaned}.txt`;
}
function setClassifiedMessage(text, kind) {
  if (!text) {
    classifiedMessage.textContent = "";
    classifiedMessage.className = "classified-message hidden";
    return;
  }
  classifiedMessage.textContent = text;
  classifiedMessage.className = `classified-message${kind ? ` ${kind}` : ""}`;
}
function renderSubjectChoices() {
  subjectRadioGroup.textContent = "";
  subjectOptionsList.textContent = "";
  for (const subject of classifiedState.subjects) {
    const label = document.createElement("label");
    label.className = "pill-option";
    const input = document.createElement("input");
    input.type = "radio";
    input.name = "classifiedSubject";
    input.value = subject;
    input.checked = subject === classifiedState.selectedSubject;
    const span = document.createElement("span");
    span.textContent = SUBJECT_DISPLAY_LABELS[subject] || subject;
    label.appendChild(input);
    label.appendChild(span);
    subjectRadioGroup.appendChild(label);
    const option = document.createElement("option");
    option.value = subject;
    subjectOptionsList.appendChild(option);
  }
}
function parseDirectoryListingHtml(htmlText, dirHref) {
  if (!htmlText || /id=["']paperForm["']/i.test(htmlText)) {
    return null;
  }
  const doc = new DOMParser().parseFromString(htmlText, "text/html");
  const baseUrl = new URL(dirHref, window.location.href);
  const anchors = Array.from(doc.querySelectorAll("a[href]"));
  const subdirs = new Set();
  const txtFiles = [];
  const seenFiles = new Set();
  for (const anchor of anchors) {
    const rawHref = anchor.getAttribute("href");
    if (!rawHref || rawHref.startsWith("?") || rawHref.startsWith("#") || rawHref.startsWith("../")) {
      continue;
    }
    let resolved;
    try {
      resolved = new URL(rawHref, baseUrl);
    } catch {
      continue;
    }
    if (resolved.origin !== baseUrl.origin || !resolved.href.startsWith(baseUrl.href)) {
      continue;
    }
    const relative = resolved.pathname.slice(baseUrl.pathname.length);
    if (!relative) {
      continue;
    }
    const cleanRelative = decodeURIComponent(relative).replace(/^\/+/, "");
    if (!cleanRelative || cleanRelative.startsWith("..")) {
      continue;
    }
    if (cleanRelative.endsWith("/")) {
      const folderName = cleanRelative.slice(0, -1);
      if (folderName && !folderName.includes("/")) {
        subdirs.add(folderName);
      }
    } else if (!cleanRelative.includes("/") && /\.txt$/i.test(cleanRelative)) {
      if (!isIgnoredTxtFilename(cleanRelative) && !seenFiles.has(cleanRelative.toLowerCase())) {
        seenFiles.add(cleanRelative.toLowerCase());
        txtFiles.push({
          name: cleanRelative,
          url: resolved.href,
        });
      }
    }
  }
  return {
    subdirs: Array.from(subdirs),
    txtFiles,
  };
}
async function fetchDirectoryListing(dirPath) {
  const dirUrl = new URL(dirPath, window.location.href).href;
  const response = await fetch(dirUrl, { cache: "no-store" });
  if (!response.ok) {
    return null;
  }
  const contentType = (response.headers.get("content-type") || "").toLowerCase();
  if (contentType && !contentType.includes("text/html")) {
    return null;
  }
  const text = await response.text();
  return parseDirectoryListingHtml(text, dirUrl);
}
function looksLikeHtmlDocument(text) {
  const trimmed = text.trimStart().toLowerCase();
  return trimmed.startsWith("<!doctype") || trimmed.startsWith("<html") || trimmed.startsWith("<head");
}
async function probeTxtFile(filePath) {
  const filename = filePath.split("/").pop();
  if (isIgnoredTxtFilename(filename)) {
    return null;
  }
  const fileUrl = new URL(filePath, window.location.href).href;
  try {
    const response = await fetch(fileUrl, { cache: "no-store" });
    if (!response.ok) {
      return null;
    }
    const contentType = (response.headers.get("content-type") || "").toLowerCase();
    if (contentType.includes("text/html")) {
      return null;
    }
    const text = await response.text();
    if (looksLikeHtmlDocument(text)) {
      return null;
    }
    return {
      name: filename,
      url: fileUrl,
      preloadedText: text,
    };
  } catch (error) {
    if (error instanceof TypeError) {
      throw error;
    }
    return null;
  }
}
async function probeChaptersInFolder(folderPath) {
  const found = [];
  const initialBatch = [];
  for (let chapterNum = 1; chapterNum <= PROBE_BATCH_SIZE; chapterNum += 1) {
    initialBatch.push(probeTxtFile(`${folderPath}chapter${chapterNum}.txt`));
  }
  const initialResults = await Promise.all(initialBatch);
  for (const item of initialResults) {
    if (item) {
      found.push(item);
    }
  }
  if (found.length === 0) {
    return found;
  }
  for (let start = PROBE_BATCH_SIZE + 1; start <= MAX_CHAPTER_PROBE; start += PROBE_BATCH_SIZE) {
    const batch = [];
    for (let chapterNum = start; chapterNum < start + PROBE_BATCH_SIZE && chapterNum <= MAX_CHAPTER_PROBE; chapterNum += 1) {
      batch.push(probeTxtFile(`${folderPath}chapter${chapterNum}.txt`));
    }
    const results = await Promise.all(batch);
    let batchHits = 0;
    for (const item of results) {
      if (item) {
        found.push(item);
        batchHits += 1;
      }
    }
    if (batchHits === 0) {
      break;
    }
  }
  return found;
}
async function scanRootForSubjects() {
  if (window.location.protocol === "file:" || classifiedState.usingLocalFiles) {
    return;
  }
  try {
    const rootListing = await fetchDirectoryListing("./");
    if (!rootListing) {
      return;
    }
    const mergedSubjects = [...DEFAULT_SUBJECTS];
    for (const subdir of rootListing.subdirs) {
      const match = subdir.match(/^papers_([a-z0-9]+)_text$/i);
      if (match) {
        const subjectCode = match[1].toUpperCase();
        if (!mergedSubjects.includes(subjectCode)) {
          mergedSubjects.push(subjectCode);
        }
      }
    }
    classifiedState.subjects = mergedSubjects;
    renderSubjectChoices();
  } catch {
    return;
  }
}
async function discoverChaptersForPaper(subject, paperName) {
  const candidateDirs = [
    `papers_${subject}_text/${paperName}/CLASSIFIED/`,
    `papers_${subject}_text/${paperName}/`,
  ];
  const chapterMap = new Map();
  for (const dirPath of candidateDirs) {
    let listing = null;
    try {
      listing = await fetchDirectoryListing(dirPath);
    } catch (error) {
      if (error instanceof TypeError) {
        throw error;
      }
    }
    if (listing && listing.txtFiles.length > 0) {
      for (const fileInfo of listing.txtFiles) {
        if (isIgnoredTxtFilename(fileInfo.name)) {
          continue;
        }
        const key = `${dirPath}${fileInfo.name}`;
        if (!chapterMap.has(key)) {
          chapterMap.set(key, {
            id: key,
            name: fileInfo.name,
            label: formatChapterLabel(fileInfo.name),
            url: fileInfo.url,
          });
        }
      }
    } else {
      const probed = await probeChaptersInFolder(dirPath);
      for (const fileInfo of probed) {
        const key = `${dirPath}${fileInfo.name}`;
        if (!chapterMap.has(key)) {
          chapterMap.set(key, {
            id: key,
            name: fileInfo.name,
            label: formatChapterLabel(fileInfo.name),
            url: fileInfo.url,
          });
          classifiedState.chapterTextCache.set(key, fileInfo.preloadedText);
        }
      }
    }
  }
  return Array.from(chapterMap.values()).sort((a, b) => naturalCompare(a.name, b.name));
}
function isRegularChemPractical(subject, paperName) {
  return subject.trim().toUpperCase() === "CHEM" && /^paper5$/i.test(paperName);
}
function updateDirectPaperOptions() {
  const practical = directPaperSelect.querySelector('option[value="5"]');
  practical.hidden = practical.disabled = isRegularChemPractical(directSubjectInput.value, "paper5");
  if (practical.disabled && practical.selected) directPaperSelect.value = "6";
}
directSubjectInput.addEventListener("input", updateDirectPaperOptions);
updateDirectPaperOptions();

async function discoverSubjectPapers(subject) {
  if (classifiedState.subjectCache.has(subject)) {
    return classifiedState.subjectCache.get(subject);
  }
  if (window.location.protocol === "file:" && !classifiedState.usingLocalFiles) {
    return { status: "file_protocol", papers: [] };
  }
  const subjectRoot = `papers_${subject}_text/`;
  let rootListing = null;
  try {
    rootListing = await fetchDirectoryListing(subjectRoot);
  } catch (error) {
    if (error instanceof TypeError) {
      return { status: "network_blocked", papers: [] };
    }
  }
  let candidatePapers = [];
  if (rootListing) {
    candidatePapers = rootListing.subdirs
      .filter((dirName) => /^paper[a-z0-9_-]*$/i.test(dirName))
      .sort(naturalCompare);
    if (candidatePapers.length === 0) {
      const emptyResult = { status: "empty", papers: [] };
      classifiedState.subjectCache.set(subject, emptyResult);
      return emptyResult;
    }
  } else {
    candidatePapers = PROBE_PAPER_NAMES;
  }
  let papers = [];
  try {
    const discovered = await Promise.all(
      candidatePapers.filter(name => !isRegularChemPractical(subject, name)).map(async (paperName) => {
        const chapters = await discoverChaptersForPaper(subject, paperName);
        if (chapters.length === 0) {
          return null;
        }
        return {
          name: paperName,
          label: formatPaperLabel(paperName),
          chapters,
        };
      })
    );
    papers = discovered.filter(Boolean).sort((a, b) => naturalCompare(a.name, b.name));
  } catch (error) {
    if (error instanceof TypeError) {
      return { status: "network_blocked", papers: [] };
    }
    return { status: "error", papers: [] };
  }
  const result = {
    status: papers.length > 0 ? "ready" : "empty",
    papers,
  };
  classifiedState.subjectCache.set(subject, result);
  return result;
}
function getSelectedPaperObject(subjectData) {
  if (!subjectData || !subjectData.papers.length) {
    return null;
  }
  return subjectData.papers.find((paper) => paper.name === classifiedState.selectedPaper) || subjectData.papers[0];
}
function getSelectedChapterObject(paperObj) {
  if (!paperObj || !paperObj.chapters.length) {
    return null;
  }
  return paperObj.chapters.find((chapter) => chapter.id === classifiedState.selectedChapterId) || null;
}
function updateClickedCountBadge() {
  const clickedInChapter = classifiedState.activeLines.filter((line) => classifiedState.clickedQuestions.has(line)).length;
  if (clickedInChapter > 0) {
    chapterClickedCount.textContent = `${clickedInChapter} clicked`;
    chapterClickedCount.classList.remove("hidden");
  } else {
    chapterClickedCount.classList.add("hidden");
  }
}
function renderChapterQuestions() {
  const query = questionFilterInput.value.trim().toLowerCase();
  const filteredRows = query
    ? classifiedState.activeRows.filter((row) => row.reference.toLowerCase().includes(query))
    : classifiedState.activeRows;
  chapterQuestionsList.textContent = "";
  chapterQuestionsCount.textContent = query
    ? `${filteredRows.length} / ${classifiedState.activeRows.length}`
    : `${classifiedState.activeLines.length}`;
  updateClickedCountBadge();
  if (classifiedState.activeLines.length === 0) {
    const note = document.createElement("div");
    note.className = "question-item-note";
    note.textContent = "This chapter file does not contain any entries yet.";
    chapterQuestionsList.appendChild(note);
    return;
  }
  if (filteredRows.length === 0) {
    const note = document.createElement("div");
    note.className = "question-item-note";
    note.textContent = `No questions match "${questionFilterInput.value.trim()}".`;
    chapterQuestionsList.appendChild(note);
    return;
  }
  for (const row of filteredRows) {
    const line = row.reference;
    const isClicked = classifiedState.clickedQuestions.has(line);
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `question-item-btn${isClicked ? " clicked" : ""}`;
    const textSpan = document.createElement("span");
    textSpan.className = "question-item-text";
    textSpan.textContent = line;
    const checkSpan = document.createElement("span");
    checkSpan.className = "question-item-check";
    checkSpan.setAttribute("aria-hidden", "true");
    checkSpan.textContent = "✓";
    btn.appendChild(textSpan);
    btn.appendChild(checkSpan);
    btn.addEventListener("click", () => {
      classifiedState.clickedQuestions.add(line);
      saveClickedQuestions(classifiedState.clickedQuestions);
      btn.classList.add("clicked");
      updateClickedCountBadge();
      paperInput.value = line;
      openChapterQuestion(row);
    });
    chapterQuestionsList.appendChild(btn);
  }
}
function openChapterQuestion(row) {
  const parsed = parsePaperReference(row.reference, getSelectedDocType());
  if (!parsed || parsed.error) {
    paperInput.value = row.reference;
    openCurrentPaper();
    return;
  }
  const urls = buildPaperUrls(parsed, undefined, row.page);
  renderPreview(parsed);
  saveHistoryItem(row.reference);
  openPdfReader(urls.viewerPdfUrl, urls.filename);
  const locationNote = urls.viewerPdfUrl.includes("#page=") ? ` on PDF page ${row.page}` : ` with search "${urls.searchTerm}"`;
  showStatus(`Opened ${urls.filename}${locationNote} in the in-page reader.`, "success");
}
async function selectChapter(chapterObj, paperObj) {
  classifiedState.selectedChapterId = chapterObj.id;
  renderClassifiedChaptersList(paperObj);
  chapterQuestionsTitle.textContent = `${classifiedState.selectedSubject} • ${paperObj.label} • ${chapterObj.label}`;
  chapterQuestionsCount.textContent = "Loading...";
  chapterClickedCount.classList.add("hidden");
  chapterQuestionsList.textContent = "";
  chapterQuestionsPanel.classList.remove("hidden");
  const chapterNumMatch = chapterObj.name.match(/^chapter[-_ ]*(\d+)\.txt$/i);
  if (chapterNumMatch) {
    directChapterInput.value = chapterNumMatch[1];
  }
  try {
    let rawText;
    if (classifiedState.chapterTextCache.has(chapterObj.id)) {
      rawText = classifiedState.chapterTextCache.get(chapterObj.id);
    } else if (chapterObj.localFile) {
      rawText = await chapterObj.localFile.text();
      classifiedState.chapterTextCache.set(chapterObj.id, rawText);
    } else {
      const response = await fetch(chapterObj.url, { cache: "no-store" });
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      rawText = await response.text();
      if (looksLikeHtmlDocument(rawText)) {
        throw new Error("Unexpected HTML response");
      }
      classifiedState.chapterTextCache.set(chapterObj.id, rawText);
    }
    const textRows = parseChapterText(rawText);
    let rows = textRows;
    try {
      let csvText = null;
      if (chapterObj.localCsvFile) {
        csvText = await chapterObj.localCsvFile.text();
      } else {
        const csvUrl = chapterObj.url.replace(/\.txt(?=$|[?#])/i, ".csv");
        const csvResponse = await fetch(csvUrl, { cache: "no-store" });
        if (csvResponse.ok) {
          const contentType = (csvResponse.headers.get("content-type") || "").toLowerCase();
          if (!contentType.includes("text/html")) csvText = await csvResponse.text();
        }
      }
      if (csvText !== null) {
        rows = validateChapterCsv(csvText, textRows);
      }
    } catch (error) {
      console.error(`Could not load page CSV for ${chapterObj.name}; using TXT list.`, error);
    }
    classifiedState.activeRows = rows;
    classifiedState.activeLines = rows.map((row) => row.reference);
    renderChapterQuestions();
  } catch {
    classifiedState.activeLines = [];
    classifiedState.activeRows = [];
    chapterQuestionsCount.textContent = "Unavailable";
    const note = document.createElement("div");
    note.className = "question-item-note";
    note.textContent = `Could not load ${chapterObj.name}. Verify the file exists and is readable.`;
    chapterQuestionsList.appendChild(note);
  }
}
function renderClassifiedChaptersList(paperObj) {
  chapterChips.textContent = "";
  if (!paperObj || paperObj.chapters.length === 0) {
    chapterSelectorSection.classList.add("hidden");
    return;
  }
  chapterSelectorSection.classList.remove("hidden");
  for (const chapter of paperObj.chapters) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `selector-chip${chapter.id === classifiedState.selectedChapterId ? " active" : ""}`;
    btn.textContent = chapter.label;
    btn.title = chapter.name;
    btn.addEventListener("click", () => {
      selectChapter(chapter, paperObj);
    });
    chapterChips.appendChild(btn);
  }
}
function renderClassifiedPapers(subjectData) {
  paperChips.textContent = "";
  chapterChips.textContent = "";
  chapterQuestionsPanel.classList.add("hidden");
  if (subjectData.status === "file_protocol" || subjectData.status === "network_blocked") {
    classifiedStatusBadge.textContent = "Local Folder Needed";
    paperSelectorSection.classList.add("hidden");
    chapterSelectorSection.classList.add("hidden");
    setClassifiedMessage(
      "Direct file:// viewing blocks automatic scanning. Run a local web server (e.g. python -m http.server), host on GitHub Pages, or click \"Load Local Folder\" above.",
      "warning"
    );
    return;
  }
  if (subjectData.status === "error") {
    classifiedStatusBadge.textContent = "Unavailable";
    paperSelectorSection.classList.add("hidden");
    chapterSelectorSection.classList.add("hidden");
    setClassifiedMessage(
      `Could not scan classified files for ${classifiedState.selectedSubject}. Try using the Subject / Paper / Chapter opener above or click Rescan.`,
      "error"
    );
    return;
  }
  if (!subjectData.papers.length) {
    classifiedStatusBadge.textContent = "Unavailable";
    paperSelectorSection.classList.add("hidden");
    chapterSelectorSection.classList.add("hidden");
    setClassifiedMessage(
      `No classified papers found for ${classifiedState.selectedSubject}. You can still enter a Subject, Paper (1-6), and Chapter above to open a specific file directly.`,
      ""
    );
    return;
  }
  setClassifiedMessage("", "");
  paperSelectorSection.classList.remove("hidden");
  const activePaper = getSelectedPaperObject(subjectData);
  classifiedState.selectedPaper = activePaper.name;
  const paperNum = extractPaperNumber(activePaper.name);
  if (paperNum && Array.from(directPaperSelect.options).some((opt) => opt.value === paperNum)) {
    directPaperSelect.value = paperNum;
  }
  const totalChapters = subjectData.papers.reduce((sum, paper) => sum + paper.chapters.length, 0);
  classifiedStatusBadge.textContent = `${totalChapters} chapter${totalChapters === 1 ? "" : "s"}`;
  for (const paper of subjectData.papers) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `selector-chip${paper.name === activePaper.name ? " active" : ""}`;
    btn.textContent = `${paper.label} (${paper.chapters.length})`;
    btn.addEventListener("click", () => {
      classifiedState.selectedPaper = paper.name;
      classifiedState.selectedChapterId = null;
      renderClassifiedPapers(subjectData);
    });
    paperChips.appendChild(btn);
  }
  renderClassifiedChaptersList(activePaper);
  const selectedChapter = getSelectedChapterObject(activePaper) || activePaper.chapters[0];
  if (selectedChapter) {
    selectChapter(selectedChapter, activePaper);
  }
}
async function loadClassifiedSubject(subject) {
  classifiedState.selectedSubject = subject;
  classifiedState.selectedPaper = null;
  classifiedState.selectedChapterId = null;
  directSubjectInput.value = subject;
  updateDirectPaperOptions();
  classifiedStatusBadge.textContent = "Scanning...";
  paperSelectorSection.classList.add("hidden");
  chapterSelectorSection.classList.add("hidden");
  chapterQuestionsPanel.classList.add("hidden");
  setClassifiedMessage(`Scanning ${subject} classified files...`, "");
  const subjectData = await discoverSubjectPapers(subject);
  if (classifiedState.selectedSubject !== subject) {
    return;
  }
  renderClassifiedPapers(subjectData);
}
async function openChapterDirectly() {
  const rawSubject = directSubjectInput.value.trim();
  updateDirectPaperOptions();
  const rawPaper = directPaperSelect.value;
  const rawChapter = directChapterInput.value.trim();
  if (!rawSubject || !rawChapter) {
    setClassifiedMessage("Please enter a subject name and a chapter number or filename.", "warning");
    return;
  }
  const subjectUpper = rawSubject.toUpperCase();
  const subjectVariants = subjectUpper === rawSubject ? [rawSubject] : [subjectUpper, rawSubject];
  const paperName = normalizeDirectPaperName(rawPaper);
  const chapterFilename = normalizeDirectChapterFilename(rawChapter);
  if (isIgnoredTxtFilename(chapterFilename)) {
    setClassifiedMessage(`"${chapterFilename}" was ignored because *ms* and *qp* files are excluded.`, "warning");
    return;
  }
  if (classifiedState.usingLocalFiles) {
    for (const subjectKey of subjectVariants) {
      const subjectData = classifiedState.subjectCache.get(subjectKey);
      if (subjectData) {
        const paperObj = subjectData.papers.find((p) => p.name.toLowerCase() === paperName.toLowerCase());
        const chapterObj = paperObj && paperObj.chapters.find((c) => c.name.toLowerCase() === chapterFilename.toLowerCase());
        if (chapterObj) {
          classifiedState.selectedSubject = subjectKey;
          classifiedState.selectedPaper = paperObj.name;
          classifiedState.selectedChapterId = chapterObj.id;
          renderSubjectChoices();
          renderClassifiedPapers(subjectData);
          return;
        }
      }
    }
    setClassifiedMessage(`Could not find ${chapterFilename} in local files for ${subjectUpper} ${formatPaperLabel(paperName)}.`, "error");
    return;
  }
  if (window.location.protocol === "file:") {
    setClassifiedMessage("Direct file:// viewing blocks file loading. Use a local web server, GitHub Pages, or click \"Load Local Folder\" above.", "warning");
    return;
  }
  classifiedStatusBadge.textContent = "Opening...";
  setClassifiedMessage(`Opening ${subjectUpper} ${formatPaperLabel(paperName)} ${chapterFilename}...`, "");
  let foundEntry = null;
  let matchedSubject = subjectUpper;
  for (const subjectCandidate of subjectVariants) {
    const candidatePaths = [
      `papers_${subjectCandidate}_text/${paperName}/CLASSIFIED/${chapterFilename}`,
      `papers_${subjectCandidate}_text/${paperName}/${chapterFilename}`,
    ];
    for (const path of candidatePaths) {
      try {
        const probed = await probeTxtFile(path);
        if (probed) {
          foundEntry = {
            id: path,
            name: probed.name,
            label: formatChapterLabel(probed.name),
            url: probed.url,
            preloadedText: probed.preloadedText,
          };
          matchedSubject = subjectCandidate;
          break;
        }
      } catch {
        setClassifiedMessage("Network/CORS error prevented loading the file. Ensure you are running on a web server or click \"Load Local Folder\".", "error");
        classifiedStatusBadge.textContent = "Unavailable";
        return;
      }
    }
    if (foundEntry) {
      break;
    }
  }
  if (!foundEntry) {
    classifiedStatusBadge.textContent = "Unavailable";
    setClassifiedMessage(
      `Could not find "${chapterFilename}" at papers_${subjectUpper}_text/${paperName}/CLASSIFIED/${chapterFilename} or papers_${subjectUpper}_text/${paperName}/${chapterFilename}.`,
      "error"
    );
    return;
  }
  if (!classifiedState.subjects.includes(matchedSubject)) {
    classifiedState.subjects.push(matchedSubject);
  }
  classifiedState.selectedSubject = matchedSubject;
  renderSubjectChoices();
  directSubjectInput.value = matchedSubject;
  classifiedState.chapterTextCache.set(foundEntry.id, foundEntry.preloadedText);
  const existingData = classifiedState.subjectCache.get(matchedSubject) || { status: "ready", papers: [] };
  existingData.status = "ready";
  let paperObj = existingData.papers.find((p) => p.name.toLowerCase() === paperName.toLowerCase());
  if (!paperObj) {
    paperObj = {
      name: paperName,
      label: formatPaperLabel(paperName),
      chapters: [],
    };
    existingData.papers.push(paperObj);
    existingData.papers.sort((a, b) => naturalCompare(a.name, b.name));
  }
  if (!paperObj.chapters.some((c) => c.id === foundEntry.id)) {
    paperObj.chapters.push({
      id: foundEntry.id,
      name: foundEntry.name,
      label: foundEntry.label,
      url: foundEntry.url,
    });
    paperObj.chapters.sort((a, b) => naturalCompare(a.name, b.name));
  }
  classifiedState.subjectCache.set(matchedSubject, existingData);
  classifiedState.selectedPaper = paperObj.name;
  classifiedState.selectedChapterId = foundEntry.id;
  renderClassifiedPapers(existingData);
}
function loadFromLocalFileList(fileList) {
  const files = Array.from(fileList || []);
  const grouped = new Map();
  const localCsvFiles = new Map();
  for (const file of files) {
    const relPath = (file.webkitRelativePath || file.name).replace(/\\/g, "/");
    if (/\.csv$/i.test(relPath)) localCsvFiles.set(relPath.toLowerCase(), file);
  }
  for (const subject of classifiedState.subjects) {
    grouped.set(subject, new Map());
  }
  for (const file of files) {
    const relPath = (file.webkitRelativePath || file.name).replace(/\\/g, "/");
    const match = relPath.match(/(?:^|\/)papers_([a-z0-9]+)_text\/(paper[^/]+)\/(?:classified\/)?([^/]+\.txt)$/i);
    if (!match) {
      continue;
    }
    const subject = match[1].toUpperCase();
    const paperName = match[2];
    if (isRegularChemPractical(subject, paperName)) continue;
    const filename = match[3];
    if (isIgnoredTxtFilename(filename)) {
      continue;
    }
    if (!classifiedState.subjects.includes(subject)) {
      classifiedState.subjects.push(subject);
    }
    if (!grouped.has(subject)) {
      grouped.set(subject, new Map());
    }
    const papersMap = grouped.get(subject);
    if (!papersMap.has(paperName)) {
      papersMap.set(paperName, []);
    }
    papersMap.get(paperName).push({
      id: relPath,
      name: filename,
      label: formatChapterLabel(filename),
      localFile: file,
      localCsvFile: localCsvFiles.get(relPath.replace(/\.txt$/i, ".csv").toLowerCase()) || null,
    });
  }
  classifiedState.usingLocalFiles = true;
  classifiedState.subjectCache.clear();
  classifiedState.chapterTextCache.clear();
  renderSubjectChoices();
  for (const subject of classifiedState.subjects) {
    const papersMap = grouped.get(subject) || new Map();
    const papers = Array.from(papersMap.entries())
      .map(([paperName, chapters]) => ({
        name: paperName,
        label: formatPaperLabel(paperName),
        chapters: chapters.sort((a, b) => naturalCompare(a.name, b.name)),
      }))
      .sort((a, b) => naturalCompare(a.name, b.name));
    classifiedState.subjectCache.set(subject, {
      status: papers.length > 0 ? "ready" : "empty",
      papers,
    });
  }
  loadClassifiedSubject(classifiedState.selectedSubject);
}
subjectRadioGroup.addEventListener("change", (event) => {
  const target = event.target;
  if (target && target.name === "classifiedSubject" && target.checked) {
    loadClassifiedSubject(target.value);
  }
});
directOpenForm.addEventListener("submit", (event) => {
  event.preventDefault();
  openChapterDirectly();
});
refreshClassifiedBtn.addEventListener("click", async () => {
  classifiedState.usingLocalFiles = false;
  classifiedState.subjects = [...DEFAULT_SUBJECTS];
  classifiedState.subjectCache.clear();
  classifiedState.chapterTextCache.clear();
  await scanRootForSubjects();
  renderSubjectChoices();
  loadClassifiedSubject(classifiedState.selectedSubject);
});
localFolderInput.addEventListener("change", (event) => {
  if (event.target.files && event.target.files.length > 0) {
    loadFromLocalFileList(event.target.files);
  }
});
questionFilterInput.addEventListener("input", () => {
  renderChapterQuestions();
});
clearClickedBtn.addEventListener("click", () => {
  classifiedState.clickedQuestions.clear();
  saveClickedQuestions(classifiedState.clickedQuestions);
  renderChapterQuestions();
});
renderSubjectChoices();
(async () => {
  try {
    const response = await fetch("papers_PHYS_text/paper_sources.json");
    if (response.ok) {
      const sources = await response.json();
      for (const [key, value] of Object.entries(sources)) {
        const parsed = parsePaperReference(key, "qp");
        physicsPaperSources.set(parsed && parsed.board === "edexcel" ? parsed.normalizedReference : key, value);
      }
    }
  } catch { /* Archive links remain available when no local source manifest exists. */ }
  for (const path of ["papers_CHEM_text/paper_aliases.json", "page_pdf_aliases.json"]) {
    try {
      const aliases = await fetch(path);
      if (aliases.ok) {
        for (const [name, bundle] of Object.entries(await aliases.json())) paperAliases.set(name, bundle);
      }
    } catch { /* Direct references still work without the alias file. */ }
  }
  try {
    const response = await fetch("papers_ICT_text/paper_sources.json");
    if (response.ok) {
      for (const [key, value] of Object.entries(await response.json())) ictPaperSources.set(key, value);
    }
  } catch { /* Direct archive links remain available without local ICT sources. */ }
  await scanRootForSubjects();
  loadClassifiedSubject(classifiedState.selectedSubject);
})();
