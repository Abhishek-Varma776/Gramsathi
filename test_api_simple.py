#!/usr/bin/env python3
"""
Simple test script to verify GramSathi AI API is working correctly.
Run this script to test all available endpoints.
"""

import requests
import json
from datetime import datetime

# Configuration
BASE_URL = "http://localhost:8001"
TIMEOUT = 5


def print_header(title):
    """Print a formatted header."""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def test_endpoint(name, url, expected_status=200):
    """Test a single endpoint and print results."""
    print(f"\n📍 Testing: {name}")
    print(f"   URL: {url}")
    
    try:
        response = requests.get(url, timeout=TIMEOUT)
        status_icon = "✅" if response.status_code == expected_status else "❌"
        print(f"   {status_icon} Status: {response.status_code}")
        
        if response.status_code == 200:
            try:
                data = response.json()
                print(f"   📄 Response:")
                print(json.dumps(data, indent=4)[:500])  # Limit output
                if len(json.dumps(data)) > 500:
                    print("   ... (response truncated)")
            except json.JSONDecodeError:
                print(f"   📄 Response (text): {response.text[:200]}")
        else:
            print(f"   ⚠️  Error: {response.text[:200]}")
        
        return response.status_code == expected_status
    
    except requests.exceptions.ConnectionError:
        print(f"   ❌ Connection Error: Cannot connect to {url}")
        print(f"   💡 Hint: Make sure the server is running")
        return False
    
    except requests.exceptions.Timeout:
        print(f"   ❌ Timeout: Server took too long to respond")
        return False
    
    except Exception as e:
        print(f"   ❌ Error: {str(e)}")
        return False


def main():
    """Run all tests."""
    print("\n🚀 GramSathi AI - API Test Suite")
    print(f"⏰ Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🌐 Base URL: {BASE_URL}")
    
    # Track results
    results = []
    
    # Test 1: Root endpoint
    print_header("Test 1: Application Info")
    results.append(test_endpoint(
        "Root Endpoint",
        f"{BASE_URL}/"
    ))
    
    # Test 2: Health check
    print_header("Test 2: Health Check")
    results.append(test_endpoint(
        "Simple Health Check",
        f"{BASE_URL}/health"
    ))
    
    # Test 3: Detailed health
    print_header("Test 3: Detailed Health Status")
    results.append(test_endpoint(
        "Monitoring Health",
        f"{BASE_URL}/api/v1/monitoring/health"
    ))
    
    # Test 4: Liveness probe
    print_header("Test 4: Liveness Probe")
    results.append(test_endpoint(
        "Liveness Check",
        f"{BASE_URL}/api/v1/monitoring/health/live"
    ))
    
    # Test 5: Readiness probe
    print_header("Test 5: Readiness Probe")
    results.append(test_endpoint(
        "Readiness Check",
        f"{BASE_URL}/api/v1/monitoring/health/ready"
    ))
    
    # Test 6: System stats
    print_header("Test 6: System Statistics")
    results.append(test_endpoint(
        "System Stats",
        f"{BASE_URL}/api/v1/monitoring/stats"
    ))
    
    # Test 7: Metrics
    print_header("Test 7: Prometheus Metrics")
    results.append(test_endpoint(
        "Metrics Endpoint",
        f"{BASE_URL}/api/v1/monitoring/metrics"
    ))
    
    # Test 8: Alerts
    print_header("Test 8: System Alerts")
    results.append(test_endpoint(
        "Alerts Endpoint",
        f"{BASE_URL}/api/v1/monitoring/alerts"
    ))
    
    # Summary
    print_header("Test Summary")
    passed = sum(results)
    total = len(results)
    success_rate = (passed / total) * 100 if total > 0 else 0
    
    print(f"\n✅ Passed: {passed}/{total}")
    print(f"❌ Failed: {total - passed}/{total}")
    print(f"📊 Success Rate: {success_rate:.1f}%")
    
    if success_rate == 100:
        print("\n🎉 All tests passed! GramSathi AI is working perfectly!")
    elif success_rate >= 75:
        print("\n✅ Most tests passed! API is mostly functional.")
    elif success_rate >= 50:
        print("\n⚠️  Some tests failed. Check the errors above.")
    else:
        print("\n❌ Many tests failed. Server may not be running or configured correctly.")
        print("💡 Try running: sudo supervisorctl status")
    
    print("\n" + "=" * 70)
    print("\n📚 For more information:")
    print("   - API Documentation: http://localhost:8001/docs")
    print("   - Application Status: /app/APPLICATION_STATUS.md")
    print("   - How to Run: /app/HOW_TO_RUN.md")
    print("\n")


if __name__ == "__main__":
    main()
