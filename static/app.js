// static/app.js
document.addEventListener("DOMContentLoaded", () => {
  // set axios auth header if token exists
  const userToken = localStorage.getItem('userToken');
  if (userToken) axios.defaults.headers.common['Authorization'] = `Bearer ${userToken}`;

  function canSpeak() {
    return typeof window !== 'undefined' && 'speechSynthesis' in window;
  }
  function speakText(text) {
    if (!canSpeak() || !text) return;
    window.speechSynthesis.cancel();
    const msg = new SpeechSynthesisUtterance(text);
    msg.rate = 1.0;
    msg.pitch = 1.0;
    window.speechSynthesis.speak(msg);
  }

  // ------------------ PREDICT (show only disease) ------------------
  function showDiseaseOnly(disease) {
    const container = document.getElementById("predictionResult");
    if (!container) return;
    container.innerHTML = "";

    const title = document.createElement("div");
    title.className = "text-lg font-semibold";
    title.innerText = `Predicted disease: ${disease}`;
    container.appendChild(title);

    // speak disease name
    if (canSpeak()) speakText(`Predicted disease is ${disease}`);
  }

  const predictBtn = document.getElementById("predictBtn");
  if (predictBtn) {
    predictBtn.addEventListener("click", async (e) => {
      e.preventDefault();
      const raw = (document.getElementById("symptoms") || {}).value || "";
      if (!raw.trim()) {
        alert("Please enter symptoms (comma separated).");
        return;
      }
      const arr = raw.split(",").map(s => s.trim().toLowerCase()).filter(Boolean);

      const resultDiv = document.getElementById("predictionResult");
      resultDiv.innerText = "Predicting...";

      try {
        const res = await axios.post('/predict-disease', { symptoms: arr });
        if (res.data.error) {
          resultDiv.innerText = "Error: " + res.data.error;
          return;
        }
        const disease = res.data.disease;
        showDiseaseOnly(disease);
      } catch (err) {
        console.error("Prediction error:", err);
        resultDiv.innerText = "Prediction failed. See console.";
      }
    });
  }

  // voice input for predict page
  const voiceInput = document.getElementById("voiceInput");
  if (voiceInput) {
    voiceInput.addEventListener("click", () => {
      const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!SpeechRec) {
        alert("Voice recognition not supported.");
        return;
      }
      const rec = new SpeechRec();
      rec.lang = 'en-IN';
      rec.interimResults = false;
      rec.maxAlternatives = 1;
      voiceInput.disabled = true;
      voiceInput.innerText = "🎙 Listening...";
      rec.onresult = (ev) => {
        const spoken = ev.results[0][0].transcript;
        const inp = document.getElementById("symptoms");
        if (inp) inp.value = spoken;
      };
      rec.onend = () => {
        voiceInput.disabled = false;
        voiceInput.innerText = "🎤 Speak";
      };
      rec.onerror = () => {
        voiceInput.disabled = false;
        voiceInput.innerText = "🎤 Speak";
        alert("Voice recognition error");
      };
      rec.start();
    });
  }

  // ------------------ Manual Precautions page support ------------------
  // Only active on /precautions page where elements exist
  const getAdviceBtn = document.getElementById("getAdviceBtn");
  const speakAdviceBtn = document.getElementById("speakAdviceBtn");
  const precResult = document.getElementById("precResult");

  if (getAdviceBtn) {
    getAdviceBtn.addEventListener("click", async () => {
      const disease = (document.getElementById("diseaseInput") || {}).value || "";
      if (!disease.trim()) {
        alert("Please enter a disease name.");
        return;
      }
      precResult.innerText = "Fetching advice...";
      try {
        const res = await axios.post("/precautions", { disease: disease });
        const data = res.data;
        const precautions = data.precautions || [];
        const disclaimer = data.disclaimer || "";
        precResult.innerHTML = `
          <ul class="list-disc pl-5 space-y-1">
            ${precautions.map(p => `<li>${p}</li>`).join("")}
          </ul>
          <p class="mt-2 text-xs text-gray-600">${disclaimer}</p>
        `;
        if (speakAdviceBtn && canSpeak()) speakAdviceBtn.classList.remove("hidden");
      } catch (err) {
        console.error("Advice fetch error:", err);
        precResult.innerText = "Failed to get advice. Try again.";
      }
    });
  }

  if (speakAdviceBtn) {
    speakAdviceBtn.addEventListener("click", () => {
      const text = precResult.innerText;
      if (!text.trim()) return;
      speakText(text);
    });
  }

  // ------------------ Hospitals/shops handlers (unchanged if present) ------------------
  async function handlePlaceSearch(btnId, inputId, listId, endpoint) {
    const btn = document.getElementById(btnId);
    if (!btn) return;
    btn.addEventListener("click", async (e) => {
      e.preventDefault();
      const city = (document.getElementById(inputId) || {}).value || "";
      const list = document.getElementById(listId);
      if (!city.trim()) {
        alert("Please enter a city name.");
        return;
      }
      list.innerHTML = "<li>Searching...</li>";
      try {
        const res = await axios.get(`${endpoint}?city=${encodeURIComponent(city)}`);
        const results = res.data.results || [];
        if (!results.length) {
          list.innerHTML = "<li>No results found.</li>";
          return;
        }
        list.innerHTML = "";
        results.forEach(r => {
          const li = document.createElement("li");
          li.className = "p-2 my-1 bg-gray-50 rounded shadow-sm flex justify-between items-center";
          li.innerHTML = `<div><strong>${r.name}</strong><div class="text-xs text-gray-500">${r.lat}, ${r.lon}</div></div>
                          <div class="text-sm"><a target="_blank" href="https://www.google.com/maps?q=${r.lat},${r.lon}" class="text-blue-600 hover:underline">Open</a></div>`;
          list.appendChild(li);
        });
      } catch (err) {
        console.error("Search error:", err);
        list.innerHTML = "<li>Failed to fetch data.</li>";
      }
    });
  }

  // handlePlaceSearch("hospBtn", "cityHosp", "hospList", "/find-hospitals");
  // handlePlaceSearch("shopBtn", "cityShop", "shopList", "/find-medicalshops");
});
