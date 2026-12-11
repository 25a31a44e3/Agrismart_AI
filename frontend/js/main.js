function val(id){return Number(document.getElementById(id).value)}

async function apiRequest(path, options = {}) {
 let response;
 try {
  response = await fetch(window.AGRISMART_API_BASE_URL + path, options);
 } catch (error) {
  throw new Error('Cannot reach the AgriSmart backend. Start the API server and try again.');
 }

 let data;
 try {
  data = await response.json();
 } catch (error) {
  if (response.status === 204) return null;
  throw new Error('The backend returned an unreadable response.');
 }

 if (!response.ok) {
  const detail = data.detail;
  const message = Array.isArray(detail)
   ? detail.map(item => item.msg).join(' ')
   : (typeof detail === 'string' ? detail : 'The request could not be completed.');
  throw new Error(message);
 }
 return data;
}

async function loadDashboardSummary() {
 const summary = document.getElementById('dashboardBackendSummary');
 try {
  const data = await apiRequest('/dashboard/summary');
  const available = Object.values(data.services).filter(status => status === 'available').length;
  summary.textContent = `Backend connected · ${data.listing_count} saved marketplace listing(s) · ${available} services available · Disease detection is not configured.`;
 } catch (error) {
  summary.textContent = error.message;
 }
}

document.addEventListener('DOMContentLoaded', () => {
 loadDashboardSummary();
 loadWeather();
 loadMarketplace();
});
