

let addresses = [];
let showTransactions = {};


loadAddresses();
setInterval(loadAddresses, 10000);


async function loadAddresses() {
    try {
        const response = await fetch('/api/addresses');
        const data = await response.json();
        if (data.success) {
            addresses = data.data;
            renderAddresses();
        }
    } catch (error) {
        console.error('Error loading addresses:', error);
    }
}

async function addAddress(event) {
    event.preventDefault();
    const input = document.getElementById('addressInput');
    const address = input.value.trim();

    if (!address) return;

    try {
        const response = await fetch('/api/addresses', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ address })
        });

        const data = await response.json();

        if (data.success) {
            input.value = '';
            await loadAddresses();
        } else {
            alert('Error: ' + data.error);
        }
    } catch (error) {
        alert('Error adding address: ' + error.message);
    }
}

async function removeAddress(address) {
    if (!confirm('Remove this address?')) return;

    try {
        const response = await fetch(`/api/addresses/${encodeURIComponent(address)}`, {
            method: 'DELETE'
        });

        const data = await response.json();

        if (data.success) {
            await loadAddresses();
        } else {
            alert('Error: ' + data.error);
        }
    } catch (error) {
        alert('Error removing address: ' + error.message);
    }
}

async function syncAll() {
    const btn = document.getElementById('syncBtn');
    
    if (btn.disabled) {
        return;
    }
    
    btn.disabled = true;
    btn.classList.add('syncing');
    btn.textContent = '⟳ Syncing...';

    try {
        const response = await fetch('/api/sync', {
            method: 'POST'
        });

        const data = await response.json();

        if (data.success) {

            await loadAddresses();
            
            btn.textContent = '✓ Synced!';
            setTimeout(() => {
                btn.textContent = '⟳ Sync Now';
            }, 2000);
        } else {
            alert('Sync error: ' + data.error);
            btn.textContent = '⟳ Sync Now';
        }
    } catch (error) {
        alert('Sync error: ' + error.message);
        btn.textContent = '⟳ Sync Now';
    } finally {
        setTimeout(() => {
            btn.disabled = false;
            btn.classList.remove('syncing');
        }, 3000);
    }
}

function toggleTransactions(address) {
    if (!address) {
        console.error('toggleTransactions called with empty address');
        return;
    }
    showTransactions[address] = !showTransactions[address];
    renderAddresses();
}

function setupEventListeners() {

    document.querySelectorAll('.btn-show-tx').forEach(btn => {
        btn.addEventListener('click', function(e) {
            e.preventDefault();
            const address = this.dataset.address;
            if (address) {
                toggleTransactions(address);
            } else {
                console.error('Button missing data-address attribute');
            }
        });
    });
    
    document.querySelectorAll('.btn-remove').forEach(btn => {
        btn.addEventListener('click', function(e) {
            e.preventDefault();
            const address = this.dataset.address;
            if (address) {
                removeAddress(address);
            }
        });
    });
}

function formatBTC(amount) {
    return amount.toFixed(8) + ' BTC';
}

function formatDate(timestamp) {
    if (!timestamp) return 'Never';
    return new Date(timestamp * 1000).toLocaleString();
}

function renderAddresses() {
    const container = document.getElementById('addressesContainer');

    if (addresses.length === 0) {
        container.innerHTML = `
            <div class="empty-state">
                <div class="empty-state-icon">₿</div>
                <h2>No addresses tracked yet</h2>
                <p>Add a Bitcoin address above to start monitoring</p>
            </div>
        `;
        return;
    }

    container.innerHTML = `
        <div class="addresses-grid">
            ${addresses.map(addr => `
                <div class="address-card">
                    <div class="address-header">
                        <div class="address-text">${addr.address}</div>
                        <button class="btn-remove" data-address="${addr.address.replace(/"/g, '&quot;')}" title="Remove address">×</button>
                    </div>

                    <div class="balance-info">
                        <div class="balance-label">BALANCE</div>
                        <div class="balance">${formatBTC(addr.balance)}</div>
                        <div class="tx-count">${addr.txCount.toLocaleString()} transaction${addr.txCount !== 1 ? 's' : ''}</div>
                        
                        ${addr.isLoading ? 
                            '<span class="status-badge badge-loading"><span class="loading-spinner"></span> Syncing</span>' :
                            addr.lastSynced ?
                                '<span class="status-badge badge-synced">✓ Synced</span>' :
                                '<span class="status-badge badge-error">! Not Synced</span>'
                        }
                    </div>

                    ${addr.transactions.length > 0 ? `
                        <div class="transactions-section">
                            <button class="btn-show-tx" data-address="${addr.address.replace(/"/g, '&quot;')}">
                                ${showTransactions[addr.address] ? '▼ Hide' : '▶ Show'} Transactions (${addr.transactions.length})
                            </button>
                            
                            ${showTransactions[addr.address] ? `
                                <div class="transactions-list">
                                    ${addr.transactions.map(tx => `
                                        <div class="transaction">
                                            <div class="tx-hash" onclick="window.open('https://blockchair.com/bitcoin/transaction/${tx.hash}', '_blank')" title="View on Blockchair">
                                                ${tx.hash.substring(0, 20)}...${tx.hash.substring(tx.hash.length - 8)}
                                            </div>
                                            <div class="tx-value ${tx.value >= 0 ? 'tx-received' : 'tx-sent'}">
                                                ${tx.value >= 0 ? '+' : ''}${formatBTC(tx.value)}
                                            </div>
                                            <div class="tx-meta">
                                                ${formatDate(tx.time)} • Block #${tx.blockHeight ? tx.blockHeight.toLocaleString() : 'Unconfirmed'}
                                            </div>
                                        </div>
                                    `).join('')}
                                </div>
                            ` : ''}
                        </div>
                    ` : ''}
                </div>
            `).join('')}
        </div>
    `;
    
    setupEventListeners();
}
