#!/usr/bin/env python3
"""
Bitcoin Address Monitor - Backend Application
Flask server with separated HTML/CSS/JS files
Uses Blockchair API for blockchain data
"""

from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import requests
import time
from datetime import datetime
from threading import Lock
import re

app = Flask(__name__)
CORS(app)

BLOCKCHAIN_API_BASE = 'https://blockchain.info'
RATE_LIMIT_DELAY = 2.0  # 2 seconds between requests (conservative)
MAX_TRANSACTIONS = 5  # Fetch only 5 latest transactions

addresses_store = {}
store_lock = Lock()
last_request_time = 0
request_lock = Lock()


def rate_limit():
    """Enforce rate limiting between API requests"""
    global last_request_time
    with request_lock:
        now = time.time()
        elapsed = now - last_request_time
        if elapsed < RATE_LIMIT_DELAY:
            time.sleep(RATE_LIMIT_DELAY - elapsed)
        last_request_time = time.time()


def validate_bitcoin_address(address):
    """Basic Bitcoin address validation"""
    patterns = [
        r'^[13][a-km-zA-HJ-NP-Z1-9]{25,34}$',
        r'^bc1[a-z0-9]{39,59}$' 
    ]
    return any(re.match(pattern, address) for pattern in patterns)


def fetch_address_data(address):
    """Fetch balance and transactions from Blockchain.com API"""
    try:
        rate_limit()
        
        url = f'{BLOCKCHAIN_API_BASE}/multiaddr'
        params = {
            'active': address,
            'n': MAX_TRANSACTIONS 
        }
        
        response = requests.get(url, params=params, timeout=30)
        
        if response.status_code == 429 or 'Rate limited' in response.text:
            print(f'Rate limited on /multiaddr, falling back to balance-only for {address}')
            
            balance_url = f'{BLOCKCHAIN_API_BASE}/balance'
            balance_response = requests.get(
                balance_url,
                params={'active': address},
                timeout=10
            )
            balance_response.raise_for_status()
            balance_data = balance_response.json()
            
            if address in balance_data:
                addr_data = balance_data[address]
                return {
                    'balance': addr_data.get('final_balance', 0) / 100000000,
                    'txCount': addr_data.get('n_tx', 0),
                    'transactions': [],  # Empty due to rate limit
                    'lastSynced': int(time.time())
                }
        
        response.raise_for_status()
        data = response.json()
        
        addresses_data = data.get('addresses', [])
        if addresses_data:
            addr_info = addresses_data[0]
            balance = addr_info.get('final_balance', 0) / 100000000
            tx_count = addr_info.get('n_tx', 0)
        else:
            wallet = data.get('wallet', {})
            balance = wallet.get('final_balance', 0) / 100000000
            tx_count = wallet.get('n_tx', 0)
        
        transactions = []
        if 'txs' in data:
            for tx in data['txs']:
                net_value = tx.get('result', 0) / 100000000 
                
                transactions.append({
                    'hash': tx.get('hash', ''),
                    'time': tx.get('time', 0),
                    'blockHeight': tx.get('block_height') or 0,  # Handle None from unconfirmed txs
                    'confirmations': 6,  # Approximate
                    'value': net_value,
                    'inputs': tx.get('vin_sz', 0),
                    'outputs': tx.get('vout_sz', 0),
                })
        
        return {
            'balance': balance,
            'txCount': tx_count,
            'transactions': transactions,
            'lastSynced': int(time.time())
        }
        
    except requests.exceptions.RequestException as e:
        print(f'Error fetching data for {address}: {str(e)}')
        raise
    except Exception as e:
        print(f'Unexpected error for {address}: {str(e)}')
        raise


# ==================== API Routes ====================

@app.route('/')
def index():
    """Serve the main HTML page"""
    return render_template('index.html')


@app.route('/api/addresses', methods=['GET'])
def get_addresses():
    """Get all tracked addresses"""
    with store_lock:
        return jsonify({
            'success': True,
            'count': len(addresses_store),
            'data': list(addresses_store.values())
        })


@app.route('/api/addresses', methods=['POST'])
def add_address():
    """Add a new address to track"""
    data = request.get_json()
    address = data.get('address', '').strip()
    
    if not address:
        return jsonify({'success': False, 'error': 'Address is required'}), 400
    
    if not validate_bitcoin_address(address):
        return jsonify({'success': False, 'error': 'Invalid Bitcoin address format'}), 400
    
    with store_lock:
        if address in addresses_store:
            return jsonify({'success': False, 'error': 'Address already tracked'}), 409
        
        addresses_store[address] = {
            'address': address,
            'balance': 0,
            'txCount': 0,
            'transactions': [],
            'lastSynced': None,
            'isLoading': True,
            'error': None
        }
    
    # Auto-sync the newly added address
    try:
        data = fetch_address_data(address)
        if data:
            with store_lock:
                addresses_store[address].update(data)
                addresses_store[address]['isLoading'] = False
                addresses_store[address]['error'] = None
    except Exception as e:
        with store_lock:
            addresses_store[address]['isLoading'] = False
            addresses_store[address]['error'] = str(e)
        return jsonify({
            'success': False,
            'error': f'Address added but sync failed: {str(e)}'
        }), 500
    
    return jsonify({
        'success': True,
        'message': 'Address added and synced successfully.',
        'data': addresses_store[address]
    }), 201


@app.route('/api/addresses/<address>', methods=['DELETE'])
def remove_address(address):
    """Remove an address from tracking"""
    with store_lock:
        if address not in addresses_store:
            return jsonify({'success': False, 'error': 'Address not found'}), 404
        
        del addresses_store[address]
    
    return jsonify({'success': True, 'message': 'Address removed'})


@app.route('/api/sync', methods=['POST'])
def sync_addresses():
    """Manually sync all addresses"""
    with store_lock:
        if not addresses_store:
            return jsonify({'success': False, 'error': 'No addresses to sync'}), 400
        
        addresses_to_sync = list(addresses_store.keys())
    
    synced_count = 0
    errors = []
    
    for address in addresses_to_sync:
        try:
            with store_lock:
                if address in addresses_store:
                    addresses_store[address]['isLoading'] = True

            data = fetch_address_data(address)
            
            if data:
                with store_lock:
                    if address in addresses_store:
                        addresses_store[address].update(data)
                        addresses_store[address]['isLoading'] = False
                        addresses_store[address]['error'] = None
                synced_count += 1
            
        except Exception as e:
            error_msg = str(e)
            errors.append(f'{address}: {error_msg}')
            
            with store_lock:
                if address in addresses_store:
                    addresses_store[address]['isLoading'] = False
                    addresses_store[address]['error'] = error_msg
    
    if errors:
        return jsonify({
            'success': False,
            'error': f'Synced {synced_count}/{len(addresses_to_sync)}. Errors: {"; ".join(errors)}'
        }), 500
    
    return jsonify({
        'success': True,
        'message': f'Successfully synced {synced_count} address(es)'
    })


@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'ok',
        'timestamp': datetime.now().isoformat(),
        'addresses_tracked': len(addresses_store)
    })


if __name__ == '__main__':
    print('Server starting on http://localhost:5001')
    print('Storage: In-Memory (no persistence)')
    print('Sync: Manual only (Blockchain.com API, no key)')
    print('Rate limit: 2s delay between requests')
    print('Frontend files: templates/ and static/')
    print('Sync button disabled during sync operations')
    print('='*60 + '\n')
    
    app.run(host='0.0.0.0', port=5001, debug=True)
