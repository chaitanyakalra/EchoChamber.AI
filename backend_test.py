import requests
import sys
import time
import json
from datetime import datetime

class EchoChamberAPITester:
    def __init__(self, base_url="https://echochamber-ai.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.analysis_id = None

    def run_test(self, name, method, endpoint, expected_status, data=None, timeout=30):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}" if endpoint else f"{self.api_url}/"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=timeout)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=timeout)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response: {json.dumps(response_data, indent=2)[:200]}...")
                    return True, response_data
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data}")
                except:
                    print(f"   Error: {response.text}")
                return False, {}

        except requests.exceptions.Timeout:
            print(f"❌ Failed - Request timeout after {timeout}s")
            return False, {}
        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_root_endpoint(self):
        """Test the root API endpoint"""
        return self.run_test("Root API Endpoint", "GET", "", 200)

    def test_analyze_endpoint_invalid_url(self):
        """Test analyze endpoint with invalid YouTube URL"""
        success, _ = self.run_test(
            "Analyze Invalid URL",
            "POST",
            "analyze",
            400,
            data={"youtube_url": "invalid-url"}
        )
        return success

    def test_analyze_endpoint_valid_url(self):
        """Test analyze endpoint with valid YouTube URL"""
        # Using a popular YouTube video that should have comments
        test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"  # Rick Roll - should have many comments
        
        success, response = self.run_test(
            "Analyze Valid YouTube URL",
            "POST", 
            "analyze",
            200,
            data={"youtube_url": test_url}
        )
        
        if success and response:
            self.analysis_id = response.get('id')
            print(f"   Analysis ID: {self.analysis_id}")
            print(f"   Status: {response.get('status')}")
            
        return success

    def test_get_analysis_result(self):
        """Test getting analysis results"""
        if not self.analysis_id:
            print("❌ Skipping - No analysis ID available")
            return False
            
        # Wait a bit for processing to start
        print("   Waiting for analysis to process...")
        time.sleep(5)
        
        success, response = self.run_test(
            "Get Analysis Result",
            "GET",
            f"analysis/{self.analysis_id}",
            200
        )
        
        if success and response:
            print(f"   Status: {response.get('status')}")
            print(f"   Video Title: {response.get('video_title', 'N/A')}")
            
            # If still processing, wait a bit more
            if response.get('status') == 'processing':
                print("   Analysis still processing, waiting...")
                time.sleep(10)
                
                # Try again
                success, response = self.run_test(
                    "Get Analysis Result (Retry)",
                    "GET",
                    f"analysis/{self.analysis_id}",
                    200
                )
                
                if success and response:
                    print(f"   Final Status: {response.get('status')}")
                    if response.get('status') == 'completed':
                        print(f"   Echo Score: {response.get('echo_score', 'N/A')}")
                        print(f"   Comments Analyzed: {response.get('analyzed_comments', 'N/A')}")
        
        return success

    def test_get_analysis_nonexistent(self):
        """Test getting non-existent analysis"""
        fake_id = "non-existent-id"
        success, _ = self.run_test(
            "Get Non-existent Analysis",
            "GET",
            f"analysis/{fake_id}",
            404
        )
        return success

    def test_download_report(self):
        """Test downloading analysis report"""
        if not self.analysis_id:
            print("❌ Skipping - No analysis ID available")
            return False
            
        # First check if analysis is completed
        check_success, check_response = self.run_test(
            "Check Analysis Status for Download",
            "GET",
            f"analysis/{self.analysis_id}",
            200
        )
        
        if not check_success or check_response.get('status') != 'completed':
            print("❌ Skipping download - Analysis not completed")
            return False
            
        success, _ = self.run_test(
            "Download Analysis Report",
            "GET",
            f"download/{self.analysis_id}",
            200,
            timeout=60
        )
        return success

    def test_get_all_analyses(self):
        """Test getting all analyses"""
        return self.run_test("Get All Analyses", "GET", "analyses", 200)

    def test_youtube_api_integration(self):
        """Test YouTube API integration with a known video"""
        print("\n🔍 Testing YouTube API Integration...")
        
        # Test with a video that should exist and have comments enabled
        test_urls = [
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ",  # Rick Roll
            "https://youtu.be/dQw4w9WgXcQ",  # Short format
        ]
        
        for url in test_urls:
            success, response = self.run_test(
                f"YouTube Integration - {url}",
                "POST",
                "analyze", 
                200,
                data={"youtube_url": url}
            )
            
            if success:
                print(f"✅ YouTube URL format accepted: {url}")
                return True
            else:
                print(f"❌ YouTube URL format failed: {url}")
        
        return False

def main():
    print("🚀 Starting EchoChamber.AI Backend API Tests")
    print("=" * 50)
    
    tester = EchoChamberAPITester()
    
    # Test sequence
    tests = [
        ("Root Endpoint", tester.test_root_endpoint),
        ("Invalid URL Handling", tester.test_analyze_endpoint_invalid_url),
        ("YouTube API Integration", tester.test_youtube_api_integration),
        ("Valid URL Analysis", tester.test_analyze_endpoint_valid_url),
        ("Get Analysis Result", tester.test_get_analysis_result),
        ("Non-existent Analysis", tester.test_get_analysis_nonexistent),
        ("Download Report", tester.test_download_report),
        ("Get All Analyses", tester.test_get_all_analyses),
    ]
    
    print(f"\n📋 Running {len(tests)} test categories...")
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        try:
            test_func()
        except Exception as e:
            print(f"❌ Test failed with exception: {str(e)}")
    
    # Print final results
    print(f"\n{'='*50}")
    print(f"📊 Final Results:")
    print(f"   Tests Run: {tester.tests_run}")
    print(f"   Tests Passed: {tester.tests_passed}")
    print(f"   Success Rate: {(tester.tests_passed/tester.tests_run)*100:.1f}%")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print(f"⚠️  {tester.tests_run - tester.tests_passed} tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())