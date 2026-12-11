async function loadWeather() {
 const status = document.getElementById('weatherStatus');
 status.textContent = 'Loading weather data...';
 try {
  const data = await apiRequest('/weather');
  const sourceLabel = data.is_live ? 'Live provider data' : 'Sample data · not live';
  document.getElementById('weatherTemperature').textContent = `${Math.round(data.current.temperature_c)}°C`;
  document.getElementById('weatherHumidity').textContent = `${data.current.humidity_percent}%`;
  document.getElementById('weatherRainChance').textContent = `${data.current.rain_chance_percent}%`;
  document.getElementById('weatherTemperatureSource').textContent = sourceLabel;
  document.getElementById('weatherHumiditySource').textContent = sourceLabel;
  document.getElementById('weatherRainSource').textContent = sourceLabel;
  status.textContent = `${data.location} · ${data.note}`;
  renderForecast(data.forecast);
 } catch (error) {
  status.textContent = `Weather could not be loaded from the backend: ${error.message}`;
 }
}

function renderForecast(days) {
 const forecast = document.getElementById('forecast');
 forecast.replaceChildren();
 days.forEach(day => {
  const card = document.createElement('div');
  card.className = 'stat';
  card.style.cssText = 'display:block;text-align:center;padding:13px';
  const label = document.createElement('small');
  label.textContent = day.day;
  const icon = document.createElement('div');
  icon.style.cssText = 'font-size:24px;margin:7px';
  icon.textContent = day.icon;
  const temperature = document.createElement('b');
  temperature.textContent = day.temperature;
  const description = document.createElement('small');
  description.style.cssText = 'display:block;margin-top:4px';
  description.textContent = day.description;
  card.append(label, icon, temperature, description);
  forecast.appendChild(card);
 });
}
