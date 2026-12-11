const pages=['dashboard','crops','disease','weather','fertilizer','market','assistant'];
const labels={dashboard:'Dashboard',crops:'Crop Advisor',disease:'Disease Scan',weather:'Weather',fertilizer:'Soil & Fertilizer',market:'Marketplace',assistant:'Voice Assistant'};
function showPage(id){pages.forEach(p=>document.getElementById(p).classList.toggle('active',p===id));document.querySelectorAll('.nav button').forEach(b=>b.classList.toggle('active',b.dataset.page===id));document.getElementById('crumb').textContent=labels[id];window.scrollTo({top:0,behavior:'smooth'});if(id==='weather')loadWeather();if(id==='market')loadMarketplace();if(id==='assistant')loadAssistantHistory()}
document.querySelectorAll('.nav button').forEach(b=>b.addEventListener('click',()=>showPage(b.dataset.page)));
