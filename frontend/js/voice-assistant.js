const assistantSessionStorageKey = 'agrismart-assistant-session';
const assistantPreferredLanguageKey = 'agrismart-assistant-language';
const assistantLanguageNames = {};
const assistantRelatedModules = {
 crop_selection: ['Crop Advisor', 'crops'],
 soil_health: ['Soil & Fertilizer', 'fertilizer'],
 nutrient_management: ['Soil & Fertilizer', 'fertilizer'],
 irrigation: ['Weather', 'weather'],
 plant_disease: ['Disease Scan', 'disease'],
 pest_management: ['Disease Scan', 'disease'],
 weather: ['Weather', 'weather'],
 market_guidance: ['Marketplace', 'market']
};
let assistantSessionId = localStorage.getItem(assistantSessionStorageKey);
if (!assistantSessionId) {
 assistantSessionId = crypto.randomUUID();
 localStorage.setItem(assistantSessionStorageKey, assistantSessionId);
}
let assistantProviderConfigured = false;
let assistantMediaRecorder = null;
let assistantMediaStream = null;
let assistantAudioChunks = [];
let assistantSending = false;

function assistantSetStatus(message) {
 document.getElementById('assistantStatus').textContent = message;
}

function assistantAppendMessage(role, text, data = {}) {
 const conversation = document.getElementById('assistantConversation');
 const item = document.createElement('article');
 item.className = `assistant-message ${role}`;
 const heading = document.createElement('strong');
 heading.textContent = role === 'user' ? 'You' : 'AgriSmart assistant';
 item.appendChild(heading);

 if (data.detectedLanguage) {
  const detected = document.createElement('small');
  detected.className = 'assistant-detected';
  detected.textContent = `Detected: ${assistantLanguageNames[data.detectedLanguage] || data.detectedLanguage}`;
  item.appendChild(detected);
 }
 if (data.answerLanguage) {
  const answerLanguage = document.createElement('small');
  answerLanguage.className = 'assistant-detected';
  answerLanguage.textContent = `Answer language: ${assistantLanguageNames[data.answerLanguage] || data.answerLanguage}`;
  item.appendChild(answerLanguage);
 }

 const body = document.createElement('p');
 body.textContent = text;
 item.appendChild(body);

 if (data.topic) {
  const topic = document.createElement('small');
  topic.className = 'assistant-detected';
  topic.textContent = `Topic: ${data.topic.replaceAll('_', ' ')}`;
  item.appendChild(topic);
 }

 const related = data.relatedModule
  ? [data.relatedModule, data.relatedPage]
  : assistantRelatedModules[data.topic];
 if (related && related[1]) {
  const moduleLink = document.createElement('button');
  moduleLink.className = 'btn outline assistant-module-link';
  moduleLink.type = 'button';
  moduleLink.textContent = `Open ${related[0]}`;
  moduleLink.addEventListener('click', () => showPage(related[1]));
  item.appendChild(moduleLink);
 }

 if (Array.isArray(data.references) && data.references.length) {
  const sourceHeading = document.createElement('strong');
  sourceHeading.className = 'assistant-source-heading';
  sourceHeading.textContent = 'Sources';
  item.appendChild(sourceHeading);
  const sources = document.createElement('ul');
  sources.className = 'assistant-sources';
  data.references.forEach(reference => {
   const entry = document.createElement('li');
   const link = document.createElement('a');
   link.href = reference.source_url;
   link.target = '_blank';
   link.rel = 'noopener noreferrer';
   link.textContent = `${reference.title} — ${reference.publisher}`;
   entry.appendChild(link);
   if (reference.publication_info) {
    const info = document.createElement('span');
    info.textContent = ` (${reference.publication_info})`;
    entry.appendChild(info);
   }
   sources.appendChild(entry);
  });
  item.appendChild(sources);
 }

 if (data.audioBase64 && data.audioContentType) {
  const bytes = Uint8Array.from(atob(data.audioBase64), character => character.charCodeAt(0));
  const player = document.createElement('audio');
  player.controls = true;
  player.src = URL.createObjectURL(new Blob([bytes], {type: data.audioContentType}));
  player.setAttribute('aria-label', 'Spoken answer');
  item.appendChild(player);
  const repeat = document.createElement('button');
  repeat.className = 'btn outline assistant-repeat';
  repeat.type = 'button';
  repeat.textContent = 'Repeat answer';
  repeat.addEventListener('click', () => {
   player.currentTime = 0;
   player.play().catch(() => assistantSetStatus('Audio playback was blocked by the browser. Use the audio controls to play it.'));
  });
  item.appendChild(repeat);
 } else if (data.audioError) {
  const note = document.createElement('small');
  note.className = 'assistant-audio-note';
  note.textContent = data.audioError;
  item.appendChild(note);
 }

 if (role === 'assistant' && data.messageId) {
  const feedback = document.createElement('div');
  feedback.className = 'assistant-feedback';
  const helpful = document.createElement('button');
  helpful.type = 'button';
  helpful.className = 'btn outline';
  helpful.textContent = 'Helpful';
  helpful.addEventListener('click', () => assistantSubmitFeedback(data.messageId, false, helpful, feedback));
  const incorrect = document.createElement('button');
  incorrect.type = 'button';
  incorrect.className = 'btn outline';
  incorrect.textContent = 'Report incorrect';
  incorrect.addEventListener('click', () => assistantSubmitFeedback(data.messageId, true, incorrect, feedback));
  feedback.append(helpful, incorrect);
  item.appendChild(feedback);
 }
 conversation.appendChild(item);
 conversation.scrollTop = conversation.scrollHeight;
 return item;
}

async function assistantSubmitFeedback(messageId, reportedIncorrect, button, container) {
 button.disabled = true;
 try {
  await apiRequest('/assistant/feedback', {
   method: 'POST',
   headers: {'Content-Type': 'application/json'},
   body: JSON.stringify({
    message_id: messageId,
    session_id: assistantSessionId,
    rating: reportedIncorrect ? 1 : 5,
    reported_incorrect: reportedIncorrect
   })
  });
  container.textContent = 'Thank you for your feedback.';
 } catch (error) {
  button.disabled = false;
  assistantSetStatus(error.message);
 }
}

function assistantRenderResponse(data) {
 assistantSessionId = data.session_id;
 localStorage.setItem(assistantSessionStorageKey, assistantSessionId);
 assistantAppendMessage('assistant', data.answer, {
  detectedLanguage: data.detected_language,
  answerLanguage: data.answer_language,
  topic: data.topic,
  relatedModule: data.related_module,
  relatedPage: data.related_page,
  references: data.references,
  audioBase64: data.audio_base64,
  audioContentType: data.audio_content_type,
  audioError: data.audio_error,
  messageId: data.message_id
 });
 if (data.related_module) {
  assistantSetStatus(`Related module: ${data.related_module}${data.audio_error ? ` · ${data.audio_error}` : ''}`);
 } else {
  assistantSetStatus(data.audio_error || '');
 }
}

async function assistantSendText() {
 if (assistantSending) return;
 const input = document.getElementById('assistantQuestion');
 const question = input.value.trim();
 if (question.length < 2) {
  assistantSetStatus('Type a question with at least two characters.');
  return;
 }
 assistantSending = true;
 document.getElementById('assistantSend').disabled = true;
 assistantAppendMessage('user', question);
 input.value = '';
 assistantSetStatus('Checking trusted sources and preparing an answer...');
 try {
  const data = await apiRequest('/assistant/chat', {
   method: 'POST',
   headers: {'Content-Type': 'application/json'},
   body: JSON.stringify({
    question,
    preferred_language: document.getElementById('assistantLanguage').value,
    session_id: assistantSessionId
   })
  });
  assistantRenderResponse(data);
 } catch (error) {
  assistantSetStatus(error.message);
 } finally {
  assistantSending = false;
  document.getElementById('assistantSend').disabled = false;
 }
}

async function assistantSendVoice(blob, mimeType) {
 const form = new FormData();
 const extension = mimeType.includes('ogg') ? 'ogg'
  : mimeType.includes('mp4') ? 'm4a'
  : mimeType.includes('wav') ? 'wav'
  : mimeType.includes('mpeg') ? 'mp3'
  : 'webm';
 form.append('file', blob, `question.${extension}`);
 form.append('preferred_language', document.getElementById('assistantLanguage').value);
 form.append('session_id', assistantSessionId);
 assistantSending = true;
 document.getElementById('assistantSend').disabled = true;
 document.getElementById('assistantMic').disabled = true;
 assistantSetStatus('Transcribing and checking trusted sources...');
 try {
  const response = await fetch(`${window.AGRISMART_API_BASE_URL}/assistant/voice`, {
   method: 'POST',
   body: form
  });
  const data = await response.json();
  if (!response.ok) {
   const detail = data.detail;
   throw new Error(typeof detail === 'string' ? detail : 'The voice request could not be completed.');
  }
  assistantAppendMessage('user', data.transcript || 'Voice question', {
   detectedLanguage: data.detected_language
  });
  assistantRenderResponse(data);
 } catch (error) {
  assistantSetStatus(error.message || 'Voice request failed. You can type your question instead.');
 } finally {
  assistantSending = false;
  document.getElementById('assistantSend').disabled = false;
  document.getElementById('assistantMic').disabled = !assistantProviderConfigured;
 }
}

async function assistantStartRecording() {
 if (assistantSending) return;
 if (!assistantProviderConfigured) {
  assistantSetStatus('Voice service is unavailable until SARVAM_API_KEY is configured on the backend.');
  return;
 }
 if (!navigator.mediaDevices || !window.MediaRecorder) {
  assistantSetStatus('This browser does not support audio recording. Type your question instead.');
  return;
 }
 try {
  assistantMediaStream = await navigator.mediaDevices.getUserMedia({audio: true});
  const preferredType = ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4']
   .find(type => MediaRecorder.isTypeSupported(type));
  assistantMediaRecorder = preferredType
   ? new MediaRecorder(assistantMediaStream, {mimeType: preferredType})
   : new MediaRecorder(assistantMediaStream);
  assistantAudioChunks = [];
  assistantMediaRecorder.addEventListener('dataavailable', event => {
   if (event.data.size) assistantAudioChunks.push(event.data);
  });
  assistantMediaRecorder.addEventListener('stop', () => {
   const mimeType = assistantMediaRecorder.mimeType || 'audio/webm';
   const recording = new Blob(assistantAudioChunks, {type: mimeType});
   assistantMediaStream.getTracks().forEach(track => track.stop());
   assistantMediaStream = null;
   document.getElementById('assistantStop').hidden = true;
   document.getElementById('assistantMic').classList.remove('listening');
   document.getElementById('assistantRecordingState').textContent = '';
   if (recording.size) assistantSendVoice(recording, mimeType.split(';')[0]);
  }, {once: true});
  assistantMediaRecorder.start();
  document.getElementById('assistantMic').classList.add('listening');
  document.getElementById('assistantMic').setAttribute('aria-label', 'Recording; stop when finished');
  document.getElementById('assistantStop').hidden = false;
  document.getElementById('assistantRecordingState').textContent = 'Listening...';
  assistantSetStatus('Recording. Speak clearly, then press Stop recording.');
 } catch (error) {
  const message = error.name === 'NotAllowedError'
   ? 'Microphone permission was denied. Allow microphone access or type your question.'
   : 'Could not start the microphone. Check your device and try typing instead.';
  assistantSetStatus(message);
 }
}

function assistantStopRecording() {
 if (assistantMediaRecorder && assistantMediaRecorder.state !== 'inactive') {
  assistantMediaRecorder.stop();
  document.getElementById('assistantMic').setAttribute('aria-label', 'Start voice recording');
 }
}

async function loadAssistantLanguages() {
 try {
  const data = await apiRequest('/assistant/languages');
  assistantProviderConfigured = data.configured;
  const selector = document.getElementById('assistantLanguage');
  data.languages.forEach(language => {
   assistantLanguageNames[language.code] = language.name;
   const option = document.createElement('option');
   option.value = language.code;
   const voiceText = language.speech_generation ? 'voice available' : 'text only';
   option.textContent = `${language.name} (${language.code}) · ${voiceText}`;
   selector.appendChild(option);
  });
  const savedLanguage = localStorage.getItem(assistantPreferredLanguageKey);
  if (savedLanguage && selector.querySelector(`option[value="${savedLanguage}"]`)) {
   selector.value = savedLanguage;
  }
  document.getElementById('assistantMic').disabled = !assistantProviderConfigured;
  const status = document.getElementById('assistantCapability');
  if (!assistantProviderConfigured) {
   status.textContent = 'Sarvam is not configured. Add SARVAM_API_KEY in backend/.env; provider calls and voice are unavailable.';
  } else {
   status.textContent = `Sarvam configured · ${data.knowledge_base_document_count} verified knowledge source(s) loaded. Speech recognition, translation, and speech generation coverage differs by language.`;
  }
 } catch (error) {
  document.getElementById('assistantCapability').textContent = error.message;
  document.getElementById('assistantMic').disabled = true;
 }
}

async function loadAssistantHistory() {
 const conversation = document.getElementById('assistantConversation');
 if (!conversation || conversation.dataset.loading === 'true') return;
 conversation.dataset.loading = 'true';
 try {
  const data = await apiRequest(`/assistant/history?session_id=${encodeURIComponent(assistantSessionId)}&limit=100`);
  conversation.replaceChildren();
  data.messages.forEach(message => assistantAppendMessage(message.role, message.content, {
   detectedLanguage: message.role === 'user' ? message.language : null,
   answerLanguage: message.role === 'assistant' ? message.language : null,
   topic: message.topic,
   references: message.references,
   messageId: message.role === 'assistant' ? message.id : null
  }));
 } catch (error) {
  assistantSetStatus(error.message);
 } finally {
  conversation.dataset.loading = 'false';
 }
}

document.getElementById('assistantSend').addEventListener('click', assistantSendText);
document.getElementById('assistantMic').addEventListener('click', assistantStartRecording);
document.getElementById('assistantStop').addEventListener('click', assistantStopRecording);
document.getElementById('assistantReloadHistory').addEventListener('click', loadAssistantHistory);
document.getElementById('assistantLanguage').addEventListener('change', event => {
 localStorage.setItem(assistantPreferredLanguageKey, event.target.value);
});
document.getElementById('assistantQuestion').addEventListener('keydown', event => {
 if (event.key === 'Enter' && !event.shiftKey) {
  event.preventDefault();
  assistantSendText();
 }
});
loadAssistantLanguages().then(loadAssistantHistory);
