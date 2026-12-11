async function fertilizerAdvice() {
 const box = document.getElementById('fertResult');
 box.className = 'result show';
 box.textContent = 'Preparing a nutrient summary...';
 const payload = {
  nitrogen: val('fn'),
  phosphorus: val('fp'),
  potassium: val('fk'),
  crop: document.getElementById('fcrop').value
 };

 try {
  const data = await apiRequest('/fertilizer/advice', {
   method: 'POST',
   headers: {'Content-Type': 'application/json'},
   body: JSON.stringify(payload)
  });
  box.replaceChildren();
  const heading = document.createElement('h3');
  heading.textContent = `🧪 Soil input summary · ${data.crop}`;
  const intro = document.createElement('p');
  intro.textContent = 'Your entered nutrient values:';
  const list = document.createElement('ul');
  list.style.cssText = 'font-size:12px;line-height:1.9';
  data.nutrients.forEach(nutrient => {
   const item = document.createElement('li');
   const label = document.createElement('b');
   label.textContent = `${nutrient.name}: `;
   item.append(label, document.createTextNode(`${nutrient.value_kg_per_ha} kg/ha recorded. ${nutrient.guidance}`));
   list.appendChild(item);
  });
  const note = document.createElement('p');
  note.textContent = data.note;
  box.append(heading, intro, list, note);
 } catch (error) {
  box.textContent = `Soil guidance could not be loaded: ${error.message}`;
 }
}
