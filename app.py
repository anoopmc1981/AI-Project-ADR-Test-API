"""
ADR Scanner Test API - Mock Fyers API Endpoints
Simulates Fyers API v3 for testing ADR scanner before production integration
"""

import json
import os
import hashlib
from datetime import datetime, timedelta
import random
from flask import Flask, request, jsonify
from flask_cors import CORS
import logging

app = Flask(__name__)
CORS(app)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
MOCK_SCENARIO = os.getenv('MOCK_SCENARIO', 'stable')
MARKET_HOURS_START = "09:15"
MARKET_HOURS_END = "15:30"
TIMEZONE = "Asia/Kolkata"

# NIFTY 50 stocks with realistic base prices and ADR data
NIFTY_50_DATA = {
    'ADANIGREEN': {'token': '12345001', 'base_price': 2850, 'adr_pct': 2.5, 'avg_volume': 8500000},
    'ADANIENT': {'token': '12345002', 'base_price': 2650, 'adr_pct': 3.1, 'avg_volume': 12500000},
    'APOLLOHOSP': {'token': '12345003', 'base_price': 6200, 'adr_pct': 2.8, 'avg_volume': 2100000},
    'ASIANPAINT': {'token': '12345004', 'base_price': 2950, 'adr_pct': 2.0, 'avg_volume': 1850000},
    'AXISBANK': {'token': '12345005', 'base_price': 1050, 'adr_pct': 2.4, 'avg_volume': 25600000},
    'BAJAJFINSV': {'token': '12345006', 'base_price': 1850, 'adr_pct': 2.6, 'avg_volume': 3200000},
    'BAJAJHLDNG': {'token': '12345007', 'base_price': 6500, 'adr_pct': 2.2, 'avg_volume': 980000},
    'BHARTIARTL': {'token': '12345008', 'base_price': 1050, 'adr_pct': 2.3, 'avg_volume': 42000000},
    'BHEL': {'token': '12345009', 'base_price': 185, 'adr_pct': 3.5, 'avg_volume': 68000000},
    'BPCL': {'token': '12345010', 'base_price': 385, 'adr_pct': 2.8, 'avg_volume': 32500000},
    'BRITANNIA': {'token': '12345011', 'base_price': 4650, 'adr_pct': 1.8, 'avg_volume': 1950000},
    'COALINDIA': {'token': '12345012', 'base_price': 285, 'adr_pct': 3.2, 'avg_volume': 125000000},
    'COLPAL': {'token': '12345013', 'base_price': 2850, 'adr_pct': 1.6, 'avg_volume': 2800000},
    'DIVISLAB': {'token': '12345014', 'base_price': 5600, 'adr_pct': 2.5, 'avg_volume': 2650000},
    'DLF': {'token': '12345015', 'base_price': 950, 'adr_pct': 3.1, 'avg_volume': 24500000},
    'DRREDDY': {'token': '12345016', 'base_price': 10500, 'adr_pct': 2.4, 'avg_volume': 1850000},
    'EICHERMOT': {'token': '12345017', 'base_price': 3850, 'adr_pct': 2.9, 'avg_volume': 2650000},
    'GAIL': {'token': '12345018', 'base_price': 185, 'adr_pct': 3.3, 'avg_volume': 125000000},
    'GRASIM': {'token': '12345019', 'base_price': 2850, 'adr_pct': 2.7, 'avg_volume': 8500000},
    'HDFCBANK': {'token': '12345020', 'base_price': 1540, 'adr_pct': 2.1, 'avg_volume': 32500000},
    'HDFCLIFE': {'token': '12345021', 'base_price': 650, 'adr_pct': 2.5, 'avg_volume': 42850000},
    'HEROMOTOCO': {'token': '12345022', 'base_price': 4250, 'adr_pct': 2.3, 'avg_volume': 1950000},
    'HINDALCO': {'token': '12345023', 'base_price': 650, 'adr_pct': 3.2, 'avg_volume': 32500000},
    'HINDPETRO': {'token': '12345024', 'base_price': 285, 'adr_pct': 3.1, 'avg_volume': 42850000},
    'HINDUNILVR': {'token': '12345025', 'base_price': 2650, 'adr_pct': 1.9, 'avg_volume': 2850000},
    'ICICIBANK': {'token': '12345026', 'base_price': 950, 'adr_pct': 2.4, 'avg_volume': 32500000},
    'ICICIPRULI': {'token': '12345027', 'base_price': 650, 'adr_pct': 2.6, 'avg_volume': 25600000},
    'IDFCFIRSTB': {'token': '12345028', 'base_price': 85, 'adr_pct': 4.2, 'avg_volume': 125000000},
    'INDIGO': {'token': '12345029', 'base_price': 3850, 'adr_pct': 3.5, 'avg_volume': 8500000},
    'INDUSINDBK': {'token': '12345030', 'base_price': 950, 'adr_pct': 2.8, 'avg_volume': 24500000},
    'INFY': {'token': '12345031', 'base_price': 1860, 'adr_pct': 2.0, 'avg_volume': 32500000},
    'JSWSTEEL': {'token': '12345032', 'base_price': 850, 'adr_pct': 2.9, 'avg_volume': 32500000},
    'KOTAKBANK': {'token': '12345033', 'base_price': 1850, 'adr_pct': 2.2, 'avg_volume': 24500000},
    'LT': {'token': '12345034', 'base_price': 3250, 'adr_pct': 2.3, 'avg_volume': 8500000},
    'LTIM': {'token': '12345035', 'base_price': 5850, 'adr_pct': 2.4, 'avg_volume': 2650000},
    'MARUTI': {'token': '12345036', 'base_price': 10500, 'adr_pct': 2.6, 'avg_volume': 2850000},
    'NESTLEIND': {'token': '12345037', 'base_price': 2850, 'adr_pct': 1.7, 'avg_volume': 2650000},
    'NTPC': {'token': '12345038', 'base_price': 285, 'adr_pct': 2.9, 'avg_volume': 125000000},
    'ONGC': {'token': '12345039', 'base_price': 285, 'adr_pct': 3.0, 'avg_volume': 125000000},
    'POWERGRID': {'token': '12345040', 'base_price': 285, 'adr_pct': 2.5, 'avg_volume': 42850000},
    'RELIANCE': {'token': '12345041', 'base_price': 2950, 'adr_pct': 2.4, 'avg_volume': 32500000},
    'SBIN': {'token': '12345042', 'base_price': 650, 'adr_pct': 2.7, 'avg_volume': 125000000},
    'SBILIFE': {'token': '12345043', 'base_price': 1850, 'adr_pct': 2.5, 'avg_volume': 8500000},
    'SUNPHARMA': {'token': '12345044', 'base_price': 1050, 'adr_pct': 2.8, 'avg_volume': 24500000},
    'TCS': {'token': '12345045', 'base_price': 3300, 'adr_pct': 1.8, 'avg_volume': 24500000},
    'TECHM': {'token': '12345046', 'base_price': 1450, 'adr_pct': 2.5, 'avg_volume': 8500000},
    'TITAN': {'token': '12345047', 'base_price': 2650, 'adr_pct': 2.6, 'avg_volume': 8500000},
    'TRENT': {'token': '12345048', 'base_price': 6850, 'adr_pct': 3.2, 'avg_volume': 2850000},
    'UPL': {'token': '12345049', 'base_price': 650, 'adr_pct': 3.3, 'avg_volume': 24500000},
    'VBL': {'token': '12345050', 'base_price': 2850, 'adr_pct': 2.4, 'avg_volume': 8500000},
    'WIPRO': {'token': '12345051', 'base_price': 445, 'adr_pct': 2.3, 'avg_volume': 24500000},
    'ZEEL': {'token': '12345052', 'base_price': 285, 'adr_pct': 4.0, 'avg_volume': 42850000},
}

class MockTokenCache:
    """Cache for mock tokens (expires after 24 hours)"""
    def __init__(self):
        self.tokens = {}
    
    def create_token(self, app_id, user_id):
        token = hashlib.sha256(f"{app_id}:{user_id}:{datetime.utcnow().timestamp()}".encode()).hexdigest()
        self.tokens[token] = {
            'created': datetime.utcnow(),
            'app_id': app_id,
            'user_id': user_id
        }
        return token
    
    def validate_token(self, token):
        if token not in self.tokens:
            return False
        
        created = self.tokens[token]['created']
        age = datetime.utcnow() - created
        return age.total_seconds() < 86400  # 24 hours

token_cache = MockTokenCache()

def generate_historical_candle(symbol, timestamp, base_price, day_offset):
    """Generate realistic OHLCV candle for a given day"""
    adr_pct = NIFTY_50_DATA[symbol]['adr_pct'] / 100
    daily_range = base_price * adr_pct
    
    # Scenario-based volatility
    if MOCK_SCENARIO == 'high_volatility':
        daily_range *= 2
    elif MOCK_SCENARIO == 'reversal':
        daily_range *= 1.5
    
    # Random open within last close +/- 0.5% 
    open_price = base_price + random.uniform(-base_price * 0.005, base_price * 0.005)
    
    # Range within calculated daily_range
    high = open_price + random.uniform(0, daily_range / 2)
    low = open_price - random.uniform(0, daily_range / 2)
    close = low + random.uniform(0, high - low)
    
    # Volume: 80-120% of average
    volume = int(NIFTY_50_DATA[symbol]['avg_volume'] * random.uniform(0.8, 1.2))
    
    return [timestamp, open_price, high, low, close, volume]

def get_crossing_scenario_price(symbol, base_price, adr, scenario_type='normal'):
    """Get price based on scenario for crossing detection"""
    if scenario_type == 'upper_cross':
        return base_price + adr * 1.05  # 5% above upper level
    elif scenario_type == 'lower_cross':
        return base_price - adr * 1.05  # 5% below lower level
    elif scenario_type == 'both_cross':
        # Alternate which direction daily
        return base_price + adr * 1.05 if hash(symbol) % 2 == 0 else base_price - adr * 1.05
    else:
        return base_price + random.uniform(-adr * 0.3, adr * 0.3)  # Within ADR band

@app.route('/token', methods=['POST'])
def get_token():
    """Mock Fyers token endpoint"""
    try:
        data = request.get_json()
        app_id_hash = data.get('appIdHash')
        code = data.get('code')
        
        if not app_id_hash or not code:
            return jsonify({'error': 'Missing appIdHash or code'}), 400
        
        # Accept any credentials for testing
        token = token_cache.create_token(app_id_hash, code)
        
        logger.info(f"Token generated for app_id_hash: {app_id_hash}")
        
        return jsonify({
            's': 'ok',
            'token': token,
            'expires_in': 86400
        }), 200
    
    except Exception as e:
        logger.error(f"Token endpoint error: {e}")
        return jsonify({'s': 'error', 'error': str(e)}), 500

@app.route('/history', methods=['GET'])
def get_history():
    """Mock Fyers historical data endpoint"""
    try:
        symbol = request.args.get('symbol', '')
        resolution = request.args.get('resolution', 'D')
        range_from = int(request.args.get('range_from', 0))
        range_to = int(request.args.get('range_to', 0))
        
        if not symbol or ':' not in symbol:
            return jsonify({'s': 'error', 'error': 'Invalid symbol format'}), 400
        
        # Extract base symbol (e.g., 'INFY' from 'NSE:INFY-EQ')
        base_symbol = symbol.split(':')[1].split('-')[0]
        
        if base_symbol not in NIFTY_50_DATA:
            return jsonify({'s': 'error', 'error': f'Symbol {base_symbol} not found'}), 404
        
        base_price = NIFTY_50_DATA[base_symbol]['base_price']
        
        # Generate candles
        candles = []
        current_ts = range_from
        day_count = 0
        
        while current_ts <= range_to and day_count < 100:  # Max 100 candles
            # Skip weekends (simplistic: assume every 5 days = 1 week)
            day_of_week = (day_count % 7)
            if day_of_week < 5:  # Monday to Friday
                candle = generate_historical_candle(base_symbol, current_ts, base_price, day_count)
                candles.append(candle)
            
            current_ts += 86400  # 1 day
            day_count += 1
        
        logger.info(f"Historical data for {base_symbol}: {len(candles)} candles")
        
        return jsonify({
            's': 'ok',
            'candles': candles
        }), 200
    
    except Exception as e:
        logger.error(f"History endpoint error: {e}")
        return jsonify({'s': 'error', 'error': str(e)}), 500

@app.route('/quotes', methods=['GET'])
def get_quotes():
    """Mock Fyers quotes API endpoint"""
    try:
        symbols_str = request.args.get('symbols', '')
        
        if not symbols_str:
            return jsonify({'s': 'error', 'error': 'No symbols provided'}), 400
        
        symbols = symbols_str.split(',')
        
        if len(symbols) > 50:
            return jsonify({'s': 'error', 'error': 'Maximum 50 symbols per request'}), 400
        
        data = {}
        current_ts = int(datetime.utcnow().timestamp())
        
        for symbol in symbols:
            if ':' not in symbol:
                continue
            
            base_symbol = symbol.split(':')[1].split('-')[0]
            
            if base_symbol not in NIFTY_50_DATA:
                continue
            
            base_price = NIFTY_50_DATA[base_symbol]['base_price']
            adr = base_price * (NIFTY_50_DATA[base_symbol]['adr_pct'] / 100)
            avg_volume = NIFTY_50_DATA[base_symbol]['avg_volume']
            
            # Determine crossing scenario
            if MOCK_SCENARIO == 'stable':
                scenario = 'normal'
            elif MOCK_SCENARIO == 'high_volatility':
                scenario = 'both_cross'
            elif MOCK_SCENARIO == 'reversal':
                scenario = 'both_cross' if hash(base_symbol) % 3 == 0 else 'normal'
            elif MOCK_SCENARIO == 'no_crossing':
                scenario = 'normal'
            else:
                # For 'upper_cross' and 'lower_cross' scenarios
                scenario = MOCK_SCENARIO if MOCK_SCENARIO in ['upper_cross', 'lower_cross'] else 'normal'
            
            ltp = get_crossing_scenario_price(base_symbol, base_price, adr, scenario)
            volume = int(avg_volume * random.uniform(0.8, 1.2))
            
            data[symbol] = {
                'ltp': round(ltp, 2),
                'ltq': random.randint(100, 500),
                'volume': volume,
                'timestamp': current_ts,
                'bid': round(ltp - 0.05, 2),
                'ask': round(ltp + 0.05, 2)
            }
        
        logger.info(f"Quotes for {len(data)} symbols")
        
        return jsonify({
            's': 'ok',
            'data': data
        }), 200
    
    except Exception as e:
        logger.error(f"Quotes endpoint error: {e}")
        return jsonify({'s': 'error', 'error': str(e)}), 500

@app.route('/master', methods=['GET'])
def get_master():
    """Mock NIFTY 50 instrument master"""
    try:
        instruments = []
        for symbol, data in NIFTY_50_DATA.items():
            instruments.append({
                'symbol': f"NSE:{symbol}-EQ",
                'token': data['token'],
                'name': symbol,
                'exchange': 'NSE',
                'series': 'EQ',
                'isin': f"INE{random.randint(100, 999)}A{random.randint(10, 99)}"
            })
        
        logger.info(f"Master data: {len(instruments)} instruments")
        
        return jsonify({
            's': 'ok',
            'instruments': instruments
        }), 200
    
    except Exception as e:
        logger.error(f"Master endpoint error: {e}")
        return jsonify({'s': 'error', 'error': str(e)}), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'ok',
        'scenario': MOCK_SCENARIO,
        'timestamp': datetime.utcnow().isoformat()
    }), 200

@app.route('/', methods=['GET'])
def index():
    """Root endpoint - API documentation"""
    return jsonify({
        'name': 'ADR Scanner Test API',
        'version': '1.0.0',
        'endpoints': {
            'POST /token': 'Get mock Fyers access token',
            'GET /history': 'Fetch historical daily candles',
            'GET /quotes': 'Get live quotes (up to 50 symbols)',
            'GET /master': 'Get NIFTY 50 instrument master',
            'GET /health': 'Health check with current scenario'
        },
        'scenario': MOCK_SCENARIO,
        'docs': 'See README.md for full API documentation'
    }), 200

if __name__ == '__main__':
    debug = os.getenv('DEBUG', 'false').lower() == 'true'
    port = int(os.getenv('PORT', 5000))
    app.run(debug=debug, host='0.0.0.0', port=port)
