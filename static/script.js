// script.js — final working version with live exchange rates

const CURRENCIES = [
  "USD","EUR","INR","JPY","GBP","AUD","CAD","CHF","CNY","HKD",
  "SGD","NZD","KRW","SEK","NOK","MXN","BRL","ZAR","RUB","TRY",
  "AED","SAR","PLN","IDR","MYR","THB","PHP","ILS","DKK","CZK"
];

// Get references to UI elements
const fromEl = document.getElementById('from');
const toEl = document.getElementById('to');
const amountEl = document.getElementById('amount');
const convertBtn = document.getElementById('convert');
const swapBtn = document.getElementById('swap');
const resultEl = document.getElementById('result');
const statusEl = document.getElementById('status');
const historyEl = document.getElementById('history');

// Populate currency dropdowns
function populateSelects() {
  CURRENCIES.forEach(cc => {
    const o1 = document.createElement('option');
    o1.value = cc; o1.textContent = cc;
    const o2 = o1.cloneNode(true);
    fromEl.appendChild(o1);
    toEl.appendChild(o2);
  });
  fromEl.value = 'USD';
  toEl.value = 'INR';
}

function setStatus(text) {
  statusEl.textContent = 'Status: ' + text;
}

function showResult(text) {
  resultEl.textContent = text;
}

// Add history item
function addHistory(text) {
  const li = document.createElement('li');
  li.textContent = new Date().toLocaleString() + ' — ' + text;
  historyEl.insertBefore(li, historyEl.firstChild);
  while (historyEl.children.length > 20) historyEl.removeChild(historyEl.lastChild);
}

// Main conversion function
async function convert() {
  const amountRaw = amountEl.value.trim();
  if (!amountRaw) { alert('Enter amount'); return; }

  const amount = parseFloat(amountRaw.replace(/,/g, ''));
  if (Number.isNaN(amount)) { alert('Invalid amount'); return; }

  const from = fromEl.value;
  const to = toEl.value;

  setStatus('fetching rate...');
  showResult('');

  try {
    // Fetch live exchange rates
    const resp = await fetch(`https://open.er-api.com/v6/latest/${from}`);
    const data = await resp.json();

    if (!data || !data.rates || !data.rates[to]) {
      throw new Error('Invalid currency or API error');
    }

    const rate = data.rates[to];
    const converted = amount * rate;

    const convertedFormatted = converted.toLocaleString(undefined, { maximumFractionDigits: 4 });
    const amountFormatted = amount.toLocaleString(undefined, { maximumFractionDigits: 4 });
    const text = `${amountFormatted} ${from} = ${convertedFormatted} ${to} (rate: ${rate.toFixed(4)})`;

    showResult(text);
    setStatus('live rate fetched ✅');
    addHistory(text);

  } catch (err) {
    setStatus('offline/error');
    showResult('Conversion failed: ' + err.message);
  }
}

// Handle currency swap
swapBtn.addEventListener('click', () => {
  const a = fromEl.value; fromEl.value = toEl.value; toEl.value = a;
});

// Convert button click
convertBtn.addEventListener('click', convert);

// Enter key triggers convert
amountEl.addEventListener('keyup', (e) => {
  if (e.key === 'Enter') convert();
});

populateSelects();
