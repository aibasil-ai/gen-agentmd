const form = document.getElementById("agentForm");
const promptInput = document.getElementById("prompt");
const apiKeyInput = document.getElementById("apiKey");
const modelInput = document.getElementById("model");
const providerInput = document.getElementById("provider");
const outputInput = document.getElementById("output");
const writeFileInput = document.getElementById("writeFile");
const forceInput = document.getElementById("force");
const generateBtn = document.getElementById("generateBtn");
const outputPreview = document.getElementById("outputPreview");
const statusEl = document.getElementById("status");
const copyBtn = document.getElementById("copyBtn");
const downloadBtn = document.getElementById("downloadBtn");

const EMPTY_OUTPUT = "尚未產生內容。";

function setStatus(message, tone = "info") {
  statusEl.textContent = message;
  statusEl.dataset.tone = tone;
}

function setLoading(isLoading) {
  generateBtn.disabled = isLoading;
  generateBtn.textContent = isLoading ? "產生中..." : "產生 AGENTS.md";
}

function updateProviderPlaceholders() {
  const provider = providerInput.value;
  if (provider === "gemini") {
    modelInput.placeholder = "gemini-2.5-flash";
    apiKeyInput.placeholder = "Gemini: AIza...";
  } else {
    modelInput.placeholder = "gpt-4o";
    apiKeyInput.placeholder = "OpenAI: sk-...";
  }
}

function getOutputText() {
  const text = outputPreview.textContent || "";
  if (!text || text.trim() === EMPTY_OUTPUT) {
    return "";
  }
  return text;
}

writeFileInput.addEventListener("change", () => {
  forceInput.disabled = !writeFileInput.checked;
});

providerInput.addEventListener("change", updateProviderPlaceholders);

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const prompt = promptInput.value.trim();
  if (!prompt) {
    setStatus("請輸入提示內容。", "error");
    return;
  }

  const payload = {
    prompt,
    api_key: apiKeyInput.value.trim(),
    model: modelInput.value.trim(),
    provider: providerInput.value,
    output: outputInput.value.trim() || "AGENTS.md",
    write_file: writeFileInput.checked,
    force: forceInput.checked,
  };

  setLoading(true);
  setStatus("送出請求中...", "info");

  try {
    const response = await fetch("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await response.json().catch(() => ({}));

    if (!response.ok || !data.ok) {
      const message = data.error || "請求失敗。";
      setStatus(message, "error");
      return;
    }

    outputPreview.textContent = data.content || "";
    if (data.wrote_file) {
      setStatus(`已寫入 ${data.path}`, "success");
    } else {
      setStatus("已產生預覽（未寫入檔案）。", "success");
    }
  } catch (error) {
    setStatus(error.message || "發生未預期的錯誤。", "error");
  } finally {
    setLoading(false);
  }
});

copyBtn.addEventListener("click", async () => {
  const text = getOutputText();
  if (!text) {
    setStatus("尚未有可複製的內容。", "error");
    return;
  }
  try {
    await navigator.clipboard.writeText(text);
    setStatus("已複製到剪貼簿。", "success");
  } catch (error) {
    setStatus("複製失敗。", "error");
  }
});

downloadBtn.addEventListener("click", () => {
  const text = getOutputText();
  if (!text) {
    setStatus("尚未有可下載的內容。", "error");
    return;
  }
  const blob = new Blob([text], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = outputInput.value.trim() || "AGENTS.md";
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
  setStatus("已開始下載。", "success");
});

outputPreview.textContent = EMPTY_OUTPUT;
setStatus("就緒。", "info");
updateProviderPlaceholders();
forceInput.disabled = !writeFileInput.checked;
