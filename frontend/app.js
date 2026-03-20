"use strict";

// State
const state = {
  validContacts: [],
  invalidContacts: [],
  exportFile: null,
};

// DOM refs
const csvInput = document.getElementById("csv-input");
const uploadArea = document.getElementById("upload-area");
const uploadError = document.getElementById("upload-error");
const csvPreview = document.getElementById("csv-preview");
const countValid = document.getElementById("count-valid");
const countInvalid = document.getElementById("count-invalid");
const contactsTbody = document.getElementById("contacts-tbody");

const sectionTemplate = document.getElementById("section-template");
const templateInput = document.getElementById("template-input");
const charCount = document.getElementById("char-count");
const messagePreview = document.getElementById("message-preview");

const sectionOptions = document.getElementById("section-options");
const delaySlider = document.getElementById("delay-slider");
const delayValue = document.getElementById("delay-value");
const timeEstimate = document.getElementById("time-estimate");
const btnSend = document.getElementById("btn-send");

const sectionProgress = document.getElementById("section-progress");
const qrAlert = document.getElementById("qr-alert");
const progressLabel = document.getElementById("progress-label");
const progressCount = document.getElementById("progress-count");
const progressBar = document.getElementById("progress-bar");
const progressLog = document.getElementById("progress-log");

const sectionResults = document.getElementById("section-results");
const resultTotal = document.getElementById("result-total");
const resultSent = document.getElementById("result-sent");
const resultFailed = document.getElementById("result-failed");
const btnDownload = document.getElementById("btn-download");
const btnReset = document.getElementById("btn-reset");

// Utility
function show(el) { el.classList.remove("hidden"); }
function hide(el) { el.classList.add("hidden"); }

function formatTime(totalSeconds) {
  if (totalSeconds < 60) return `${totalSeconds}s`;
  const m = Math.floor(totalSeconds / 60);
  const s = totalSeconds % 60;
  return s === 0 ? `${m}m` : `${m}m ${s}s`;
}

function nowLabel() {
  const d = new Date();
  return d.toTimeString().slice(0, 8);
}

function appendLog(text, cls) {
  const line = document.createElement("div");
  line.className = "log-line";
  line.innerHTML = `<span class="log-time">${nowLabel()}</span><span class="log-msg ${cls}">${text}</span>`;
  progressLog.appendChild(line);
  progressLog.scrollTop = progressLog.scrollHeight;
}

// CSV upload
csvInput.addEventListener("change", () => {
  if (csvInput.files.length) handleFileUpload(csvInput.files[0]);
});

uploadArea.addEventListener("dragover", (e) => {
  e.preventDefault();
  uploadArea.classList.add("drag-over");
});

uploadArea.addEventListener("dragleave", () => {
  uploadArea.classList.remove("drag-over");
});

uploadArea.addEventListener("drop", (e) => {
  e.preventDefault();
  uploadArea.classList.remove("drag-over");
  const file = e.dataTransfer.files[0];
  if (file) handleFileUpload(file);
});

async function handleFileUpload(file) {
  hide(uploadError);
  hide(csvPreview);

  const formData = new FormData();
  formData.append("file", file);

  try {
    const res = await fetch("/api/upload-csv", { method: "POST", body: formData });
    const data = await res.json();

    if (!res.ok) {
      showError(uploadError, data.detail || "Upload failed");
      return;
    }

    state.validContacts = data.valid;
    state.invalidContacts = data.invalid;

    countValid.textContent = `${data.total_valid} valid`;
    countInvalid.textContent = `${data.total_invalid} invalid`;

    renderContactTable(data.valid, data.invalid);
    show(csvPreview);

    if (data.total_valid > 0) {
      show(sectionTemplate);
      show(sectionOptions);
      updateTimeEstimate();
      checkSendReady();
    }
  } catch (err) {
    showError(uploadError, "Network error — is the server running?");
  }
}

function renderContactTable(valid, invalid) {
  contactsTbody.innerHTML = "";
  let rowNum = 1;

  valid.forEach((c) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${rowNum++}</td>
      <td>${escapeHtml(c.name)}</td>
      <td>${escapeHtml(c.phone)}</td>
      <td><span class="status-dot dot-sent"></span>Valid</td>
    `;
    contactsTbody.appendChild(tr);
  });

  invalid.forEach((c) => {
    const tr = document.createElement("tr");
    tr.classList.add("row-invalid");
    tr.innerHTML = `
      <td>${rowNum++}</td>
      <td>${escapeHtml(c.name)}</td>
      <td>${escapeHtml(c.phone)}</td>
      <td><span class="status-dot dot-failed"></span><span class="row-reason">${escapeHtml(c.reason)}</span></td>
    `;
    contactsTbody.appendChild(tr);
  });
}

function escapeHtml(str) {
  if (!str) return "";
  return str.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function showError(el, msg) {
  el.textContent = msg;
  show(el);
}

// Template
templateInput.addEventListener("input", () => {
  const text = templateInput.value;
  charCount.textContent = text.length;
  updatePreview(text);
  checkSendReady();
});

async function updatePreview(template) {
  if (!template.trim()) {
    messagePreview.textContent = "Your preview will appear here as you type.";
    return;
  }

  const sampleName = state.validContacts.length > 0 ? state.validContacts[0].name : "John";

  try {
    const res = await fetch("/api/preview-message", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ template, sample_name: sampleName }),
    });
    const data = await res.json();
    messagePreview.textContent = data.preview || "";
  } catch {
    messagePreview.textContent = template.replaceAll("{name}", sampleName);
  }
}

// Options
delaySlider.addEventListener("input", () => {
  delayValue.textContent = delaySlider.value;
  updateTimeEstimate();
});

function updateTimeEstimate() {
  const count = state.validContacts.length;
  const delay = parseInt(delaySlider.value, 10);
  if (count === 0) {
    timeEstimate.textContent = "";
    return;
  }
  const totalSeconds = (count - 1) * delay;
  timeEstimate.textContent = `Estimated time for ${count} contacts: ${formatTime(totalSeconds)} (excluding send time)`;
}

function checkSendReady() {
  const hasContacts = state.validContacts.length > 0;
  const hasTemplate = templateInput.value.trim().length > 0;
  btnSend.disabled = !(hasContacts && hasTemplate);
}

// Send
btnSend.addEventListener("click", startSend);

function startSend() {
  show(sectionProgress);
  sectionProgress.scrollIntoView({ behavior: "smooth" });
  hide(sectionResults);
  progressLog.innerHTML = "";
  progressBar.style.width = "0%";
  progressLabel.textContent = "Initialising...";
  progressCount.textContent = `0 / ${state.validContacts.length}`;
  btnSend.disabled = true;
  state.exportFile = null;

  const payload = {
    contacts: state.validContacts,
    template: templateInput.value,
    delay_seconds: parseInt(delaySlider.value, 10),
  };

  const evtSource = new EventSource("/api/send?" + new URLSearchParams());

  fetch("/api/send", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  }).then((res) => {
    if (!res.ok || !res.body) {
      appendLog("Failed to start send — check server logs", "log-failed");
      btnSend.disabled = false;
      return;
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    function readChunk() {
      reader.read().then(({ done, value }) => {
        if (done) {
          appendLog("Stream closed", "log-info");
          checkSendReady();
          return;
        }

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop();

        lines.forEach((line) => {
          if (line.startsWith("data: ")) {
            try {
              const event = JSON.parse(line.slice(6));
              handleEvent(event);
            } catch {
              // non-JSON line, ignore
            }
          }
        });

        readChunk();
      });
    }

    readChunk();
  }).catch(() => {
    appendLog("Connection error — is the server running?", "log-failed");
    checkSendReady();
  });
}

function handleEvent(event) {
  const total = state.validContacts.length;

  switch (event.event) {
    case "qr_required":
      show(qrAlert);
      appendLog("Waiting for QR code scan...", "log-info");
      progressLabel.textContent = "Scan QR code in the browser window";
      break;

    case "session_ready":
      hide(qrAlert);
      appendLog("WhatsApp Web session ready", "log-info");
      progressLabel.textContent = "Session ready — starting sends";
      break;

    case "sending":
      progressLabel.textContent = `Sending to ${event.name} (${event.phone})`;
      progressCount.textContent = `${event.index} / ${event.total}`;
      appendLog(`Sending to ${event.name} — ${event.phone}`, "log-info");
      break;

    case "progress": {
      const pct = Math.round((event.index / total) * 100);
      progressBar.style.width = pct + "%";
      progressCount.textContent = `${event.index} / ${event.total}`;

      const isOk = event.status === "sent";
      const cls = isOk ? "log-sent" : "log-failed";
      const dot = isOk ? "dot-sent" : "dot-failed";
      appendLog(
        `<span class="status-dot ${dot}"></span>${event.name} — ${event.status}`,
        cls
      );
      break;
    }

    case "complete":
      progressBar.style.width = "100%";
      progressLabel.textContent = "Complete";
      state.exportFile = event.summary.export_file;
      showResults(event.summary);
      break;

    case "error":
      appendLog("Error: " + event.message, "log-failed");
      progressLabel.textContent = "Error — check logs";
      checkSendReady();
      break;
  }
}

function showResults(summary) {
  show(sectionResults);
  sectionResults.scrollIntoView({ behavior: "smooth" });

  resultTotal.textContent = summary.total;
  resultSent.textContent = summary.sent;
  resultFailed.textContent = summary.failed;

  if (summary.export_file) {
    const filename = summary.export_file.split(/[\\/]/).pop();
    btnDownload.disabled = false;
    btnDownload.onclick = () => {
      window.location.href = "/api/exports/" + encodeURIComponent(filename);
    };
  }

  checkSendReady();
}

// Reset
btnReset.addEventListener("click", () => {
  state.validContacts = [];
  state.invalidContacts = [];
  state.exportFile = null;

  csvInput.value = "";
  templateInput.value = "";
  charCount.textContent = "0";
  messagePreview.textContent = "Your preview will appear here as you type.";
  progressLog.innerHTML = "";
  progressBar.style.width = "0%";
  progressLabel.textContent = "Waiting...";
  progressCount.textContent = "0 / 0";
  delaySlider.value = 10;
  delayValue.textContent = "10";

  hide(csvPreview);
  hide(uploadError);
  hide(sectionTemplate);
  hide(sectionOptions);
  hide(sectionProgress);
  hide(sectionResults);
  hide(qrAlert);
  btnSend.disabled = true;
  btnDownload.disabled = true;

  window.scrollTo({ top: 0, behavior: "smooth" });
});
