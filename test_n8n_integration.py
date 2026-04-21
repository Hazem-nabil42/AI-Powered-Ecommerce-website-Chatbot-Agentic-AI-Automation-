#!/usr/bin/env python
"""
N8N Webhook Integration Test & Validation Script
Tests the complete N8N webhook integration for product deals automation.
"""

import os
import sys
import json
import time
import requests
from datetime import datetime
from typing import Dict, Optional
from pathlib import Path

# Configuration
N8N_WEBHOOK_URL = os.getenv("N8N_WEBHOOK_URL", "http://localhost:5678/webhook-test/post-tweet")
N8N_API_KEY = os.getenv("N8N_API_KEY", "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJkZjI0NzE5Ni0wY2QxLTQyMjItYjk1OC1kZWVmODI0YTI4NmMiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiMDYwYTYzODQtMjA0OC00OWJjLWE4ODAtZjQ1OTQxOGQ2OGIxIiwiaWF0IjoxNzc2MjEzMzAwfQ.4uboa9-UxTGDVsBEGQPKEg7ZaLTNh-2V6LC4ZrZ_agg")
N8N_API_BASE = "http://localhost:5678/api/v1"


class N8NTester:
    def __init__(self, webhook_url: str, api_key: str = ""):
        self.webhook_url = webhook_url
        self.api_key = api_key
        self.session = requests.Session()
        if api_key:
            self.session.headers.update({"X-N8N-API-KEY": api_key})
        self.results = {"passed": 0, "failed": 0, "warnings": 0}

    def log_success(self, message: str):
        """Log success message."""
        print(f"✅ {message}")
        self.results["passed"] += 1

    def log_error(self, message: str):
        """Log error message."""
        print(f"❌ {message}")
        self.results["failed"] += 1

    def log_warning(self, message: str):
        """Log warning message."""
        print(f"⚠️  {message}")
        self.results["warnings"] += 1

    def test_webhook_connectivity(self) -> bool:
        """Test if N8N webhook endpoint is reachable."""
        print("\n🔍 TEST 1: Webhook Connectivity")
        print("-" * 60)
        
        try:
            response = requests.get(
                self.webhook_url.replace("/webhook/deals", ""),
                timeout=5,
            )
            if response.status_code < 500:
                self.log_success(f"N8N service is reachable at {self.webhook_url}")
                return True
            else:
                self.log_error(f"N8N returned error: {response.status_code}")
                return False
        except requests.exceptions.ConnectionError:
            self.log_error(f"Cannot connect to N8N at {self.webhook_url}")
            print(f"   Make sure N8N is running: docker compose up -d n8n")
            return False
        except Exception as e:
            self.log_error(f"Connectivity test failed: {str(e)}")
            return False

    def test_webhook_payload(self) -> bool:
        """Test sending a sample product deal to the webhook."""
        print("\n🔍 TEST 2: Webhook Payload Delivery")
        print("-" * 60)
        
        # Sample product deal payload
        payload = {
            "id": 12345,
            "title": "منتج عينة لاختبار N8N",
            "title_en": "Sample Product for N8N Testing",
            "price": 199.99,
            "original_price": 299.99,
            "discount": 33,
            "link": "https://dlild.com/go/12345/",
            "image": "https://via.placeholder.com/400x300?text=Test+Product",
            "platform": "amazon",
            "category": "إلكترونيات",
            "brand": "Test Brand",
            "timestamp": datetime.now().isoformat(),
        }
        
        try:
            response = requests.post(
                self.webhook_url,
                json=payload,
                timeout=10,
            )
            
            if response.status_code in [200, 201, 202, 204]:
                self.log_success(f"Webhook received payload (Status: {response.status_code})")
                if response.text:
                    self.log_success(f"Response: {response.text[:100]}")
                return True
            else:
                self.log_error(f"Webhook returned error status: {response.status_code}")
                print(f"   Response: {response.text}")
                return False
                
        except Exception as e:
            self.log_error(f"Failed to send webhook payload: {str(e)}")
            return False

    def test_webhook_with_multiple_prices(self) -> bool:
        """Test webhook with various price combinations."""
        print("\n🔍 TEST 3: Multiple Price Scenarios")
        print("-" * 60)
        
        scenarios = [
            {
                "name": "High Discount Deal",
                "discount": 75,
                "current": 99.99,
                "original": 399.99,
            },
            {
                "name": "Moderate Discount",
                "discount": 25,
                "current": 149.99,
                "original": 199.99,
            },
            {
                "name": "No Discount (Standard)",
                "discount": 0,
                "current": 499.99,
                "original": 499.99,
            },
        ]
        
        passed = 0
        for scenario in scenarios:
            payload = {
                "id": 10000 + passed,
                "title": f"Test - {scenario['name']}",
                "price": scenario["current"],
                "original_price": scenario["original"],
                "discount": scenario["discount"],
                "link": f"https://dlild.com/go/10000{passed}/",
                "image": "https://via.placeholder.com/400x300",
                "platform": "amazon",
            }
            
            try:
                response = requests.post(
                    self.webhook_url,
                    json=payload,
                    timeout=10,
                )
                
                if response.status_code in [200, 201, 202, 204]:
                    self.log_success(f"{scenario['name']}: {scenario['discount']}% off")
                    passed += 1
                else:
                    self.log_error(f"{scenario['name']}: Failed with status {response.status_code}")
                    
            except Exception as e:
                self.log_error(f"{scenario['name']}: {str(e)}")
        
        return passed == len(scenarios)

    def test_webhook_error_handling(self) -> bool:
        """Test webhook error handling with invalid payloads."""
        print("\n🔍 TEST 4: Error Handling & Validation")
        print("-" * 60)
        
        invalid_payloads = [
            {"name": "Empty Payload", "payload": {}},
            {"name": "Missing Title", "payload": {"id": 1, "price": 100}},
            {"name": "Negative Price", "payload": {"id": 1, "title": "Test", "price": -50}},
            {"name": "Invalid Discount", "payload": {"id": 1, "title": "Test", "price": 100, "discount": 150}},
        ]
        
        passed = 0
        for scenario in invalid_payloads:
            try:
                response = requests.post(
                    self.webhook_url,
                    json=scenario["payload"],
                    timeout=10,
                )
                
                # Webhook should either reject or handle gracefully
                if response.status_code in [200, 201, 202, 204, 400, 422]:
                    self.log_success(f"{scenario['name']}: Handled correctly")
                    passed += 1
                else:
                    self.log_warning(f"{scenario['name']}: Status {response.status_code}")
                    
            except Exception as e:
                self.log_warning(f"{scenario['name']}: Exception {str(e)}")
        
        return passed > 0

    def test_n8n_api_connectivity(self) -> bool:
        """Test N8N REST API connectivity (if API key available)."""
        print("\n🔍 TEST 5: N8N REST API Connectivity")
        print("-" * 60)
        
        if not self.api_key:
            self.log_warning("N8N_API_KEY not configured, skipping API tests")
            return True
        
        try:
            response = requests.get(
                f"{N8N_API_BASE}/workflows",
                headers={"X-N8N-API-KEY": self.api_key},
                timeout=5,
            )
            
            if response.status_code == 200:
                workflows = response.json()
                count = len(workflows) if isinstance(workflows, list) else workflows.get("data", [])
                self.log_success(f"N8N API accessible - {count} workflows found")
                return True
            else:
                self.log_error(f"N8N API returned: {response.status_code}")
                return False
                
        except Exception as e:
            self.log_error(f"N8N API test failed: {str(e)}")
            return False

    def test_webhook_latency(self) -> bool:
        """Test webhook response latency."""
        print("\n🔍 TEST 6: Webhook Latency & Performance")
        print("-" * 60)
        
        payload = {
            "id": 99999,
            "title": "Latency Test Product",
            "price": 199.99,
            "platform": "amazon",
        }
        
        latencies = []
        for i in range(3):
            try:
                start_time = time.time()
                response = requests.post(
                    self.webhook_url,
                    json=payload,
                    timeout=10,
                )
                latency = (time.time() - start_time) * 1000  # Convert to ms
                latencies.append(latency)
                
                if 50 <= latency <= 5000:  # Acceptable range
                    self.log_success(f"Request {i+1}: {latency:.1f}ms")
                else:
                    self.log_warning(f"Request {i+1}: {latency:.1f}ms (slower than expected)")
                    
            except Exception as e:
                self.log_error(f"Request {i+1} failed: {str(e)}")
        
        if latencies:
            avg_latency = sum(latencies) / len(latencies)
            self.log_success(f"Average latency: {avg_latency:.1f}ms")
            return True
        
        return False

    def run_all_tests(self) -> Dict:
        """Run all tests and return results."""
        print("\n" + "=" * 70)
        print("🚀 N8N WEBHOOK INTEGRATION TEST SUITE")
        print("=" * 70)
        print(f"Webhook URL: {self.webhook_url}")
        print(f"N8N Base URL: {N8N_API_BASE}")
        print(f"API Key Available: {'Yes' if self.api_key else 'No'}")
        print("=" * 70)
        
        tests = [
            self.test_webhook_connectivity,
            self.test_webhook_payload,
            self.test_webhook_with_multiple_prices,
            self.test_webhook_error_handling,
            self.test_n8n_api_connectivity,
            self.test_webhook_latency,
        ]
        
        for test in tests:
            try:
                test()
            except Exception as e:
                print(f"\n❌ Test {test.__name__} crashed: {str(e)}")
                self.results["failed"] += 1
            
            time.sleep(0.5)  # Small delay between tests
        
        self._print_summary()
        return self.results

    def _print_summary(self):
        """Print test summary."""
        total = self.results["passed"] + self.results["failed"]
        success_rate = (self.results["passed"] / total * 100) if total > 0 else 0
        
        print("\n" + "=" * 70)
        print("📊 TEST SUMMARY")
        print("=" * 70)
        print(f"✅ Passed:  {self.results['passed']}")
        print(f"❌ Failed:  {self.results['failed']}")
        print(f"⚠️  Warnings: {self.results['warnings']}")
        print(f"📈 Success Rate: {success_rate:.1f}%")
        print("=" * 70)
        
        if self.results["failed"] == 0:
            print("🎉 All tests passed! N8N integration is working correctly.")
        else:
            print("⚠️  Some tests failed. Review the errors above.")


def main():
    """Main entry point."""
    print("\n📝 N8N Webhook Integration Test")
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    # Create tester
    tester = N8NTester(
        webhook_url=N8N_WEBHOOK_URL,
        api_key=N8N_API_KEY,
    )
    
    # Run tests
    results = tester.run_all_tests()
    
    # Exit with appropriate code
    sys.exit(0 if results["failed"] == 0 else 1)


if __name__ == "__main__":
    main()
