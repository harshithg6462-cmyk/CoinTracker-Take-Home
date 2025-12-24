# Bitcoin Address Monitoring Service

A read-only Bitcoin address tracker that allows users to monitor balances and transactions for Bitcoin addresses without using any database or persistent storage.

## Implementations

### **Python Flask**
- **Backend**: Flask (Python)
- **Frontend**: Vanilla HTML/CSS/JS
- **Features**: Clean separation, professional structure, elegant dark UI
- **Run**: See [Python Setup](#python-setup)

## CRITICAL: API Limitations & Rate Limits

**All implementations use public blockchain APIs without API keys**, which have strict rate limits:

### 🔄 Blockchain.com API (Used by Python versions)

**Current Implementation:** Python Flask app uses Blockchain.com with smart fallback

**Endpoints:**
- `/multiaddr` - **Primary endpoint**, provides balance + up to 50 transactions (working now!)
- `/balance` - **Fallback endpoint**, works well for balance & transaction count only

**Rate Limits:**
- **IP-based limiting** (exact limits undocumented)
- **429 errors** possible with heavy usage
- **Typical wait time:** 30 minutes to 2 hours if limited

**Smart Fallback (Python):**
- Uses `/multiaddr` for balance + transactions (working now!)
- If rate limited → Falls back to `/balance` endpoint for balance-only
- **Result:** Balance & count always work, transactions usually available!

### What Gets Fetched

- **Balance**: Always accurate (satoshis to BTC)
- **Transaction count**: Total number of transactions
- **Transaction history**: Up to 50 transactions (working via `/multiaddr` endpoint!)

**Good News:** The `/multiaddr` endpoint is working well and not rate limited! You should see full transaction history.

## Features

- Add/remove Bitcoin addresses dynamically
- View balances and transaction counts (always works!)
- Browse recent transaction history (up to 5 transactions when available)
- **Manual sync only** (no automatic background sync without API key)
- **Smart fallback** - Balance works even if transactions are rate limited
- Handles addresses efficiently with minimal API usage
- Uses Blockchain.com API with conservative rate limiting
- Rate limiting with exponential backoff retry logic
- **Sync button protection** - Gray pulsing animation, prevents spam
- Elegant dark glassmorphic UI with smooth animations

---

## Setup Instructions

**Prerequisites:**
- Python 3.8+
- pip

**Installation:**
```bash
cd /path/to/CoinTrackerTakeHome
pip install flask flask-cors requests
```

**Run:**
```bash
python3 app.py
```

**Access:** http://localhost:5000

**Configuration:**
```python
# In app.py
BLOCKCHAIN_API_BASE = 'https://blockchain.info'
RATE_LIMIT_DELAY = 2.0  # seconds between requests
MAX_TRANSACTIONS = 50   # per address (when available)
```

**Smart Fallback:**
- If `/rawaddr` is rate limited, automatically uses `/balance` endpoint
- Balance and transaction count always work
- Transaction history loads when API allows

**Sync Button Protection:**
- Button turns **gray** and **pulses** during sync
- Shows **"✓ Synced!"** on successful completion
- **3-second cooldown** after each sync to prevent spam
- Prevents multiple simultaneous API calls

---

### Syncing Data

- **Manual sync only**: Click "Sync Now" button in the header
- **No automatic sync**: Prevents hitting API rate limits without an API key
- **Wait between syncs**: Allow 2-3 seconds between sync operations
- Loading indicator shows when sync is in progress
- **Recent transactions**: Shows last 20 transactions per address
- **Full balance**: Complete balance and transaction count always accurate

**Rate Limit Protection:**
- Automatic background sync is commented out by default
- To enable automatic sync: Get a Blockchair API key and uncomment sync code
- Free tier: 30 requests/minute, resets daily at 00:00 UTC
- Exceeding limits results in IP blacklist (430/434/503 errors)

---

##  Architecture

### Data Flow

1. **User adds address** → Frontend sends POST to `/api/addresses`
2. **Backend validates** → Stores in memory → Marks for sync
3. **User clicks "Sync Now"** → Backend fetches from Blockchain.com API
4. **Smart fallback** → If rate limited, uses balance-only endpoint
5. **Rate limiter** → Ensures 2s delays between requests
6. **User views data** → Frontend displays balances and transactions
---

## API Documentation

**Key Endpoints:**
- `GET /api/addresses` - Get all tracked addresses
- `POST /api/addresses` - Add new address
- `DELETE /api/addresses/:address` - Remove address
- `GET /api/addresses/:address/transactions` - Get transactions
- `POST /api/sync` - Trigger manual sync

---

## Assumptions

### Storage

1. **No restart recovery**: Data is lost when the server restarts

### Bitcoin Addresses

1. **Read-only tracking**: No private keys or signing capabilities
2. **Valid addresses only**: Basic validation using `bitcoin-address-validation` library

### API Rate Limits

1. **Blockchain.com API limits**: Assumed rate limits exist, implemented 500ms delay between requests
2. **Sequential processing**: Addresses synced one at a time to avoid overwhelming API
3. **Graceful degradation**: If API fails, error is logged but app continues

### Large Addresses

1. **Transaction limit**: Maximum 1000 transactions fetched per address
2. **Pagination supported**: Backend supports paginated transaction retrieval
3. **Performance trade-off**: Balances loading state during initial sync

---

## Limitations

### Known Limitations

1. **No Persistence**
   - All data lost on server restart
   - No backup or recovery mechanism

2. **Transaction Limit**
   - Only first 200 transactions fetched per address during sync
   - Addresses with large transaction counts may not show all data
   - This limit prevents rate limiting issues with Blockchain.com API

3. **No Authentication**
   - Anyone can add/remove addresses
   - No user separation or access control

5. **API Rate Limits**
   - Dependent on Blockchain.com API availability
   - May hit rate limits with many addresses

---

### Testing

### Testing Addresses

**Small addresses (recommended for testing):**
```
bc1q0sg9rdst255gtldsmcf8rk0764avqy2h2ksqs5
3E8ociqZa9mZUSwGdSmAEMAoAxBK3FNDcd
```

**Large addresses (may hit rate limits):**
```
bc1qm34lsc65zpw79lxes69zkqmk6ee3ewf0j77s3h  (156k+ transactions)
```

---

### Production Recommendations

1. **Get an API key**:
   - Blockchair: Contact info@blockchair.com
   - Paid services: Alchemy, Infura, QuickNode, BlockCypher

2. **Implement caching**:
   - Cache balance/transaction data for 5-10 minutes
   - Reduce redundant API calls

3. **Use multiple API providers**:
   - Fallback chain: Blockchair → Mempool.space → BlockCypher
   - Distribute load across providers

4. **Add queue system**:
   - Bull, RabbitMQ, or Redis Queue
   - Process requests sequentially with proper delays
