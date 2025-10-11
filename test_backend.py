#!/usr/bin/env python3
"""
Quick test script for PocketLLM Portal Backend
Tests all major endpoints
"""

import requests
import json
import time

BASE_URL = "http://localhost:5001/api/v1"

def test_health():
    """Test health endpoint"""
    print("\n=== Testing Health Endpoint ===")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    return response.status_code == 200

def test_create_session():
    """Test session creation"""
    print("\n=== Testing Create Session ===")
    data = {"userId": "test_user_123"}
    response = requests.post(f"{BASE_URL}/sessions", json=data)
    print(f"Status: {response.status_code}")
    session_data = response.json()
    print(f"Response: {json.dumps(session_data, indent=2)}")
    return session_data.get('sessionId'), response.status_code == 201

def test_inference(session_id):
    """Test inference endpoint"""
    print("\n=== Testing Inference ===")
    data = {
        "messages": [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Hello, what is AI?"}
        ],
        "sessionId": session_id,
        "parameters": {"temperature": 0.7, "maxTokens": 256}
    }
    response = requests.post(f"{BASE_URL}/inference", json=data)
    print(f"Status: {response.status_code}")
    inference_data = response.json()
    print(f"Response: {json.dumps(inference_data, indent=2)}")
    return response.status_code == 200

def test_cache(session_id):
    """Test caching"""
    print("\n=== Testing Cache (Same Message) ===")
    data = {
        "messages": [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Hello, what is AI?"}
        ],
        "sessionId": session_id,
        "parameters": {"temperature": 0.7, "maxTokens": 256}
    }
    
    # First request - should not be cached
    start = time.time()
    response1 = requests.post(f"{BASE_URL}/inference", json=data)
    latency1 = time.time() - start
    
    # Second request - should be cached
    start = time.time()
    response2 = requests.post(f"{BASE_URL}/inference", json=data)
    latency2 = time.time() - start
    
    print(f"First request latency: {latency1*1000:.2f}ms, Cached: {response1.json().get('isCached')}")
    print(f"Second request latency: {latency2*1000:.2f}ms, Cached: {response2.json().get('isCached')}")
    
    return response1.json().get('isCached') == False and response2.json().get('isCached') == True

def test_get_session(session_id):
    """Test get session"""
    print("\n=== Testing Get Session ===")
    response = requests.get(f"{BASE_URL}/sessions/{session_id}")
    print(f"Status: {response.status_code}")
    print(f"Messages count: {len(response.json().get('messages', []))}")
    return response.status_code == 200

def test_admin_metrics():
    """Test admin metrics"""
    print("\n=== Testing Admin Metrics ===")
    response = requests.get(f"{BASE_URL}/admin/metrics")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    return response.status_code == 200

def test_cache_stats():
    """Test cache stats"""
    print("\n=== Testing Cache Stats ===")
    response = requests.get(f"{BASE_URL}/admin/cache/stats")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    return response.status_code == 200

def test_logs():
    """Test logs endpoint"""
    print("\n=== Testing Logs ===")
    response = requests.get(f"{BASE_URL}/admin/logs?limit=5")
    print(f"Status: {response.status_code}")
    logs = response.json().get('logs', [])
    print(f"Retrieved {len(logs)} log entries")
    if logs:
        print(f"Latest log: {logs[0]}")
    return response.status_code == 200

def test_delete_session(session_id):
    """Test delete session"""
    print("\n=== Testing Delete Session ===")
    response = requests.delete(f"{BASE_URL}/sessions/{session_id}")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    return response.status_code == 200

def run_all_tests():
    """Run all tests"""
    print("=" * 60)
    print("PocketLLM Portal Backend - Test Suite")
    print("=" * 60)
    
    results = []
    
    # Test 1: Health check
    try:
        success = test_health()
        results.append(("Health Check", success))
    except Exception as e:
        print(f"ERROR: {e}")
        results.append(("Health Check", False))
    
    # Test 2: Create session
    try:
        session_id, success = test_create_session()
        results.append(("Create Session", success))
    except Exception as e:
        print(f"ERROR: {e}")
        results.append(("Create Session", False))
        return results
    
    # Test 3: Inference
    try:
        success = test_inference(session_id)
        results.append(("Inference", success))
    except Exception as e:
        print(f"ERROR: {e}")
        results.append(("Inference", False))
    
    # Test 4: Cache (send same message twice)
    try:
        time.sleep(0.5)  # Small delay
        success = test_cache(session_id)
        results.append(("Caching", success))
    except Exception as e:
        print(f"ERROR: {e}")
        results.append(("Caching", False))
    
    # Test 5: Get session
    try:
        success = test_get_session(session_id)
        results.append(("Get Session", success))
    except Exception as e:
        print(f"ERROR: {e}")
        results.append(("Get Session", False))
    
    # Test 6: Admin metrics
    try:
        success = test_admin_metrics()
        results.append(("Admin Metrics", success))
    except Exception as e:
        print(f"ERROR: {e}")
        results.append(("Admin Metrics", False))
    
    # Test 7: Cache stats
    try:
        success = test_cache_stats()
        results.append(("Cache Stats", success))
    except Exception as e:
        print(f"ERROR: {e}")
        results.append(("Cache Stats", False))
    
    # Test 8: Logs
    try:
        success = test_logs()
        results.append(("Logs", success))
    except Exception as e:
        print(f"ERROR: {e}")
        results.append(("Logs", False))
    
    # Test 9: Delete session
    try:
        success = test_delete_session(session_id)
        results.append(("Delete Session", success))
    except Exception as e:
        print(f"ERROR: {e}")
        results.append(("Delete Session", False))
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Results Summary")
    print("=" * 60)
    
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    for test_name, success in results:
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"{status} - {test_name}")
    
    print("=" * 60)
    print(f"Total: {passed}/{total} tests passed")
    print("=" * 60)
    
    return passed == total

if __name__ == "__main__":
    try:
        success = run_all_tests()
        exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nTests interrupted by user")
        exit(1)
    except Exception as e:
        print(f"\n\nFATAL ERROR: {e}")
        exit(1)
