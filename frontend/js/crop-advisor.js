let lastCropResponse = null;

async function recommendCrop() {
 const box = document.getElementById('cropResult');
 box.className = 'result show';
 box.textContent = 'Analyzing your inputs with the rule-based crop advisor...';

 const payload = {
  nitrogen: val('n'),
  phosphorus: val('p'),
  potassium: val('k'),
  temperature_c: val('temp'),
  humidity_percent: val('humidity'),
  soil_ph: val('ph'),
  rainfall_mm: val('rain'),
  soil_type: document.getElementById('soil').value
 };

 try {
  lastCropResponse = await apiRequest('/crops/recommend', {
   method: 'POST',
   headers: {'Content-Type': 'application/json'},
   body: JSON.stringify(payload)
  });
  renderCropRecommendations(box, payload, lastCropResponse);
 } catch (error) {
  lastCropResponse = null;
  box.className = 'result show';
  box.textContent = `Crop recommendation failed: ${error.message}`;
 }
}

function renderCropRecommendations(box, inputs, response) {
 box.replaceChildren();
 const heading = document.createElement('h3');
 heading.textContent = '🌱 Example crop suggestions · Rule-based';
 box.appendChild(heading);

 response.recommendations.forEach((recommendation, index) => {
  const entry = document.createElement('div');
  entry.style.margin = '12px 0';
  const title = document.createElement('b');
  title.textContent = `${index + 1}. ${recommendation.name}`;
  const score = document.createElement('span');
  score.className = 'tag';
  score.textContent = `${recommendation.score}% demo suitability`;
  const track = document.createElement('div');
  track.style.cssText = 'height:7px;background:#d8e8d5;border-radius:10px;margin:7px 0';
  const bar = document.createElement('div');
  bar.style.cssText = `height:7px;width:${recommendation.score}%;background:#2b8755;border-radius:10px`;
  track.appendChild(bar);
  const reason = document.createElement('p');
  reason.style.margin = '4px 0';
  reason.textContent = recommendation.reason;
  entry.append(title, score, track, reason);
  box.appendChild(entry);
 });

 const summary = document.createElement('p');
 summary.innerHTML = `<b>Input summary:</b> N ${inputs.nitrogen}, P ${inputs.phosphorus}, K ${inputs.potassium}, pH ${inputs.soil_ph}, ${inputs.soil_type} soil.`;
 box.appendChild(summary);
 const note = document.createElement('p');
 note.textContent = response.note;
 box.appendChild(note);
 const download = document.createElement('button');
 download.className = 'btn';
 download.type = 'button';
 download.textContent = 'Download result';
 download.addEventListener('click', downloadReport);
 box.appendChild(download);
 const disclaimer = document.createElement('p');
 disclaimer.className = 'hint';
 disclaimer.textContent = 'Scores are illustrative rule-based demo values, not trained-model predictions or agronomic guarantees.';
 box.appendChild(disclaimer);
}

function resetCrop() {
 [['n',90],['p',42],['k',43],['temp',25],['humidity',80],['ph',6.5],['rain',200]].forEach(([id,value]) => {
  document.getElementById(id).value = value;
 });
 document.getElementById('cropResult').className = 'result';
 document.getElementById('cropResult').replaceChildren();
 lastCropResponse = null;
}

function downloadReport() {
 if (!lastCropResponse) return;
 const inputs = ['n','p','k','temp','humidity','ph','rain']
  .map(id => `${id}: ${document.getElementById(id).value}`).join('\n');
 const recommendations = lastCropResponse.recommendations
  .map((item, index) => `${index + 1}. ${item.name} — ${item.score}%: ${item.reason}`).join('\n');
 const text = [
  'AgriSmart AI - Rule-Based Crop Recommendation',
  inputs,
  '',
  recommendations,
  '',
  lastCropResponse.note
 ].join('\n');
 const url = URL.createObjectURL(new Blob([text], {type: 'text/plain'}));
 const anchor = document.createElement('a');
 anchor.href = url;
 anchor.download = 'AgriSmart-crop-report.txt';
 anchor.click();
 URL.revokeObjectURL(url);
}
