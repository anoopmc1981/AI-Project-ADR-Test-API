"""
Test suite for ADR Scanner Test API
"""

import pytest
import json
import os
import sys
from datetime import datetime, timedelta

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app, NIFTY_50_DATA, generate_historical_candle

@pytest.fixture
def client():
    """Flask test client"""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

class TestTokenEndpoint:
    """Tests for /token endpoint"""
    
    def test_token_generation(self, client):
        """Test successful token generation"""
        response = client.post('/token', 
            json={
                'appIdHash': 'test_hash',
                'appType': 'web',
                'code': 'test_code'
            }
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['s'] == 'ok'
        assert 'token' in data
        assert data['expires_in'] == 86400
    
    def test_token_missing_params(self, client):
        """Test token with missing parameters"""
        response = client.post('/token', json={})
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
    
    def test_token_format(self, client):
        """Test token format"""
        response = client.post('/token',
            json={
                'appIdHash': 'test',
                'appType': 'web',
                'code': 'test'
            }
        )
        
        data = json.loads(response.data)
        token = data['token']
        
        # Token should be hex string (SHA256)
        assert len(token) == 64
        assert all(c in '0123456789abcdef' for c in token)

class TestHistoryEndpoint:
    """Tests for /history endpoint"""
    
    def test_history_valid_symbol(self, client):
        """Test historical data for valid symbol"""
        now = datetime.utcnow()
        range_from = int((now - timedelta(days=30)).timestamp())
        range_to = int(now.timestamp())
        
        response = client.get(f'/history',
            query_string={
                'symbol': 'NSE:INFY-EQ',
                'resolution': 'D',
                'range_from': range_from,
                'range_to': range_to
            }
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['s'] == 'ok'
        assert 'candles' in data
        assert len(data['candles']) > 0
    
    def test_history_invalid_symbol(self, client):
        """Test historical data for invalid symbol"""
        response = client.get('/history',
            query_string={
                'symbol': 'NSE:INVALID-EQ',
                'resolution': 'D'
            }
        )
        
        assert response.status_code == 404
        data = json.loads(response.data)
        assert data['s'] == 'error'
    
    def test_history_missing_symbol(self, client):
        """Test historical data without symbol"""
        response = client.get('/history')
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['s'] == 'error'
    
    def test_candle_format(self, client):
        """Test candle data format"""
        now = datetime.utcnow()
        range_from = int((now - timedelta(days=20)).timestamp())
        range_to = int(now.timestamp())
        
        response = client.get('/history',
            query_string={
                'symbol': 'NSE:TCS-EQ',
                'resolution': 'D',
                'range_from': range_from,
                'range_to': range_to
            }
        )
        
        data = json.loads(response.data)
        candle = data['candles'][0]
        
        # Candle format: [timestamp, open, high, low, close, volume]
        assert len(candle) == 6
        assert isinstance(candle[0], int)  # timestamp
        assert isinstance(candle[1], (int, float))  # open
        assert isinstance(candle[2], (int, float))  # high
        assert isinstance(candle[3], (int, float))  # low
        assert isinstance(candle[4], (int, float))  # close
        assert isinstance(candle[5], int)  # volume
        
        # Validate OHLC relationships
        assert candle[2] >= candle[1]  # high >= open
        assert candle[2] >= candle[4]  # high >= close
        assert candle[3] <= candle[1]  # low <= open
        assert candle[3] <= candle[4]  # low <= close

class TestQuotesEndpoint:
    """Tests for /quotes endpoint"""
    
    def test_quotes_single_symbol(self, client):
        """Test quotes for single symbol"""
        response = client.get('/quotes',
            query_string={'symbols': 'NSE:INFY-EQ'}
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['s'] == 'ok'
        assert 'NSE:INFY-EQ' in data['data']
    
    def test_quotes_multiple_symbols(self, client):
        """Test quotes for multiple symbols"""
        symbols = 'NSE:INFY-EQ,NSE:TCS-EQ,NSE:WIPRO-EQ'
        response = client.get('/quotes',
            query_string={'symbols': symbols}
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert len(data['data']) == 3
    
    def test_quotes_max_symbols(self, client):
        """Test quotes with maximum symbols (50)"""
        symbols = ','.join(f'NSE:{s}-EQ' for s in list(NIFTY_50_DATA.keys())[:50])
        response = client.get('/quotes',
            query_string={'symbols': symbols}
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert len(data['data']) == 50
    
    def test_quotes_exceeds_max(self, client):
        """Test quotes exceeding maximum symbols"""
        symbols = ','.join(f'NSE:{s}-EQ' for s in NIFTY_50_DATA.keys())
        response = client.get('/quotes',
            query_string={'symbols': symbols}
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
    
    def test_quotes_missing_symbols(self, client):
        """Test quotes without symbols"""
        response = client.get('/quotes')
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
    
    def test_quote_format(self, client):
        """Test quote data format"""
        response = client.get('/quotes',
            query_string={'symbols': 'NSE:INFY-EQ,NSE:TCS-EQ'}
        )
        
        data = json.loads(response.data)
        quote = data['data']['NSE:INFY-EQ']
        
        # Quote format
        assert 'ltp' in quote
        assert 'timestamp' in quote
        assert 'volume' in quote
        assert isinstance(quote['ltp'], (int, float))
        assert isinstance(quote['volume'], int)

class TestMasterEndpoint:
    """Tests for /master endpoint"""
    
    def test_master_data(self, client):
        """Test master data retrieval"""
        response = client.get('/master')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['s'] == 'ok'
        assert 'instruments' in data
        assert len(data['instruments']) == 50  # NIFTY 50
    
    def test_master_format(self, client):
        """Test master data format"""
        response = client.get('/master')
        
        data = json.loads(response.data)
        instrument = data['instruments'][0]
        
        # Required fields
        assert 'symbol' in instrument
        assert 'token' in instrument
        assert 'name' in instrument
        assert 'exchange' in instrument
        assert 'series' in instrument
        
        # Format checks
        assert instrument['exchange'] == 'NSE'
        assert instrument['series'] == 'EQ'
        assert instrument['symbol'].startswith('NSE:')
        assert instrument['symbol'].endswith('-EQ')

class TestHealthEndpoint:
    """Tests for /health endpoint"""
    
    def test_health_check(self, client):
        """Test health check endpoint"""
        response = client.get('/health')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'ok'
        assert 'scenario' in data
        assert 'timestamp' in data

class TestRootEndpoint:
    """Tests for / endpoint"""
    
    def test_root_documentation(self, client):
        """Test root endpoint returns API documentation"""
        response = client.get('/')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'name' in data
        assert 'endpoints' in data
        assert 'POST /token' in data['endpoints']

class TestCrossingScenarios:
    """Tests for ADR crossing scenarios"""
    
    def test_stable_scenario(self, client):
        """Test stable scenario (small ADR)"""
        os.environ['MOCK_SCENARIO'] = 'stable'
        
        response = client.get('/quotes',
            query_string={'symbols': 'NSE:INFY-EQ'}
        )
        
        data = json.loads(response.data)
        quote = data['data']['NSE:INFY-EQ']
        base_price = NIFTY_50_DATA['INFY']['base_price']
        adr = base_price * (NIFTY_50_DATA['INFY']['adr_pct'] / 100)
        
        # In stable scenario, price should be within 0.3 * ADR of base
        assert abs(quote['ltp'] - base_price) <= adr * 0.3
    
    def test_crossing_data_consistency(self, client):
        """Test that ADR data is consistent across requests"""
        # Get historical data
        now = datetime.utcnow()
        range_from = int((now - timedelta(days=20)).timestamp())
        range_to = int(now.timestamp())
        
        hist_response = client.get('/history',
            query_string={
                'symbol': 'NSE:WIPRO-EQ',
                'resolution': 'D',
                'range_from': range_from,
                'range_to': range_to
            }
        )
        
        hist_data = json.loads(hist_response.data)
        
        # Calculate ADR from historical data
        candles = hist_data['candles'][-14:]  # Last 14 candles
        ranges = [candle[2] - candle[3] for candle in candles]  # high - low
        calculated_adr = sum(ranges) / len(ranges)
        
        # Compare with expected ADR
        base_price = NIFTY_50_DATA['WIPRO']['base_price']
        expected_adr = base_price * (NIFTY_50_DATA['WIPRO']['adr_pct'] / 100)
        
        # Should be reasonably close (within 50%)
        ratio = calculated_adr / expected_adr
        assert 0.5 <= ratio <= 2.0

class TestErrorHandling:
    """Tests for error handling"""
    
    def test_malformed_json(self, client):
        """Test handling of malformed JSON"""
        response = client.post('/token',
            data='invalid json',
            content_type='application/json'
        )
        
        # Should handle gracefully
        assert response.status_code in [400, 500]
    
    def test_invalid_query_params(self, client):
        """Test handling of invalid query parameters"""
        response = client.get('/history',
            query_string={
                'symbol': 'NSE:INFY-EQ',
                'range_from': 'invalid_number'
            }
        )
        
        assert response.status_code in [400, 500]

if __name__ == '__main__':
    pytest.main([__file__, '-v'])
