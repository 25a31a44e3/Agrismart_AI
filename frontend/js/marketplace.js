async function loadMarketplace() {
 const status = document.getElementById('listingStatus');
 status.textContent = 'Loading saved listings...';
 try {
  const data = await apiRequest('/marketplace/listings');
  renderMarketplaceListings(data.items);
  status.textContent = `${data.count} saved listing(s) in the marketplace database.`;
 } catch (error) {
  status.textContent = `Saved listings are unavailable: ${error.message}`;
 }
}

function renderMarketplaceListings(listings) {
 const container = document.getElementById('newListings');
 container.replaceChildren();
 if (!listings.length) {
  const empty = document.createElement('p');
  empty.className = 'hint';
  empty.textContent = 'No saved listings yet.';
  container.appendChild(empty);
  return;
 }

 listings.forEach(listing => {
  const item = document.createElement('div');
  item.className = 'market-item';
  const details = document.createElement('div');
  const name = document.createElement('b');
  name.textContent = `🌿 ${listing.product_name} · ${listing.category}`;
  const location = document.createElement('small');
  location.textContent = `${listing.location} · ${listing.quantity_quintals} quintals`;
  const contact = document.createElement('small');
  contact.textContent = `Contact: ${listing.contact_details}`;
  details.append(name, location, contact);

  const actions = document.createElement('div');
  const price = document.createElement('div');
  price.className = 'price';
  price.textContent = `₹${new Intl.NumberFormat('en-IN', {maximumFractionDigits: 2}).format(listing.price_per_quintal_inr)}/quintal`;
  const remove = document.createElement('button');
  remove.className = 'btn outline';
  remove.type = 'button';
  remove.textContent = 'Delete';
  remove.setAttribute('aria-label', `Delete ${listing.product_name} listing`);
  remove.addEventListener('click', () => deleteListing(listing.id));
  actions.append(price, remove);
  item.append(details, actions);
  container.appendChild(item);
 });
}

async function addListing() {
 const name = document.getElementById('produce').value.trim();
 const category = document.getElementById('category').value;
 const quantity = val('quantity');
 const price = val('mprice');
 const location = document.getElementById('location').value.trim();
 const contact = document.getElementById('contact').value.trim();
 const status = document.getElementById('listingStatus');
 if (!name || !location || !contact || !Number.isFinite(quantity) || quantity <= 0 || !Number.isFinite(price) || price <= 0) {
  status.textContent = 'Complete all fields with a positive quantity and price.';
  return;
 }

 status.textContent = 'Saving listing...';
 try {
  await apiRequest('/marketplace/listings', {
   method: 'POST',
   headers: {'Content-Type': 'application/json'},
   body: JSON.stringify({
    product_name: name,
    category,
    quantity_quintals: quantity,
    price_per_quintal_inr: price,
    location,
    contact_details: contact
   })
  });
  ['produce','quantity','mprice','location','contact'].forEach(id => {
   document.getElementById(id).value = '';
  });
  await loadMarketplace();
  await loadDashboardSummary();
 } catch (error) {
  status.textContent = `Listing could not be saved: ${error.message}`;
 }
}

async function deleteListing(listingId) {
 const status = document.getElementById('listingStatus');
 status.textContent = 'Deleting listing...';
 try {
  await apiRequest(`/marketplace/listings/${encodeURIComponent(listingId)}`, {method: 'DELETE'});
  await loadMarketplace();
  await loadDashboardSummary();
 } catch (error) {
  status.textContent = `Listing could not be deleted: ${error.message}`;
 }
}
