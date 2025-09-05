// This array will be filled with data from our backend
let gpus = [];

// This is the main function that starts our application
async function initializeApp() {
    const spinner = document.getElementById('loading-spinner');
    const table = document.getElementById('gpu-table');
    const tableBody = document.getElementById('gpu-table-body');

    spinner.style.display = 'flex';
    table.style.display = 'none';
    tableBody.innerHTML = '';

    const controller = new AbortController();
    // === THIS IS THE ONLY CHANGE ===
    // Increased timeout from 90 seconds to 10 minutes
    const timeoutId = setTimeout(() => {
        console.log('Request timed out.');
        controller.abort();
    }, 600000); // 10 minutes timeout (600 * 1000 milliseconds)

    try {
        const response = await fetch('http://127.0.0.1:5000/api/gpus', {
            signal: controller.signal,
            cache: 'no-store'
        });

        clearTimeout(timeoutId);

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        gpus = await response.json();
        
        renderTable();
        
    } catch (error) {
        if (error.name === 'AbortError') {
            console.error("Fetch aborted due to timeout.");
            tableBody.innerHTML = `<tr><td colspan="4">Server neodpověděl včas. Zkuste to prosím znovu.</td></tr>`;
        } else {
            console.error("Could not fetch GPU data:", error);
            tableBody.innerHTML = `<tr><td colspan="4">Chyba při načítání dat ze serveru. Je backend spuštěný?</td></tr>`;
        }
    } finally {
        spinner.style.display = 'none';
        table.style.display = 'table';
    }
}

// ... (The rest of your scripts.js file remains the same) ...

function calculateValue(price, performance) {
    if (performance === 0 || !price) return Infinity;
    return Math.round(price / performance);
}

function renderTable() {
    const tableBody = document.getElementById('gpu-table-body');
    tableBody.innerHTML = '';

    gpus.forEach(gpu => {
        const row = document.createElement('tr');
        const priceDisplay = gpu.price ? `${gpu.price.toLocaleString('cs-CZ')} Kč` : 'Cena nenalezena';
        const value = calculateValue(gpu.price, gpu.performance);
        const valueDisplay = (value !== 'N/A' && value !== Infinity) ? `${value.toLocaleString('cs-CZ')} Kč/bod` : 'N/A';

        row.innerHTML = `
            <td><a href="${gpu.link}" target="_blank">${gpu.model}</a></td>
            <td>${gpu.performance}</td>
            <td>${priceDisplay}</td>
            <td>${valueDisplay}</td>
        `;
        tableBody.appendChild(row);
    });
}

let isAscending = true; 
const sortableHeaders = document.querySelectorAll('th[data-sort-key]');
sortableHeaders.forEach(header => {
    header.addEventListener('click', () => {
        const sortKey = header.dataset.sortKey;
        gpus.sort((a, b) => {
            let valA, valB;
            if (sortKey === 'value') {
                valA = calculateValue(a.price, a.performance);
                valB = calculateValue(b.price, b.performance);
            } else if (sortKey === 'price') {
                valA = a.price === null ? Infinity : a.price;
                valB = b.price === null ? Infinity : b.price;
            } else {
                valA = a[sortKey];
                valB = b[sortKey];
            }
            let comparison = 0;
            if (valA > valB) {
                comparison = 1;
            } else if (valA < valB) {
                comparison = -1;
            }
            return isAscending ? comparison : -comparison;
        });
        isAscending = !isAscending;
        renderTable();
    });
});

initializeApp();