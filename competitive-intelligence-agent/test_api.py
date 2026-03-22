"""Test script for Competitive Intelligence API"""

import requests
import time
import json

# API base URL
BASE_URL = "http://localhost:8000"


def test_api():
    """Test the FastAPI endpoints"""

    print("=" * 70)
    print("TESTING COMPETITIVE INTELLIGENCE API")
    print("=" * 70)

    # 1. Health check
    print("\n1. Testing health check endpoint...")
    response = requests.get(f"{BASE_URL}/")
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.json()}")

    # 2. Start analysis
    print("\n2. Starting analysis for 'Stripe'...")
    analysis_request = {
        "company_name": "Stripe",
        "include_visualizations": True
    }
    response = requests.post(f"{BASE_URL}/analyze", json=analysis_request)
    print(f"   Status: {response.status_code}")
    print(f"   Response: {json.dumps(response.json(), indent=2)}")

    company_name = "Stripe"

    # 3. Poll status
    print(f"\n3. Polling status for '{company_name}'...")
    max_wait = 120  # 2 minutes
    poll_interval = 5  # 5 seconds
    elapsed = 0

    while elapsed < max_wait:
        response = requests.get(f"{BASE_URL}/status/{company_name}")
        status_data = response.json()
        status = status_data.get("status")

        print(f"   [{elapsed}s] Status: {status}")

        if status == "completed":
            print(f"   [OK] Analysis completed!")
            print(f"   Cost: ${status_data.get('total_cost', 0):.4f}")
            print(f"   Tokens: {status_data.get('total_tokens', 0)}")
            print(f"   Report: {status_data.get('report_path')}")
            break
        elif status == "failed":
            print(f"   [ERROR] Analysis failed: {status_data.get('error')}")
            return

        time.sleep(poll_interval)
        elapsed += poll_interval

    if elapsed >= max_wait:
        print(f"   [TIMEOUT] Analysis took too long")
        return

    # 4. Get full results
    print(f"\n4. Retrieving full results for '{company_name}'...")
    response = requests.get(f"{BASE_URL}/result/{company_name}")
    if response.status_code == 200:
        result = response.json()
        print(f"   [OK] Retrieved results")
        print(f"   Features: {len(result.get('features', {}).get('features', {}))}")
        print(f"   Competitors: {', '.join(result.get('competitors', []))}")
        print(f"   Visualizations: {len(result.get('visualizations', []))}")
    else:
        print(f"   [ERROR] Failed to retrieve results: {response.status_code}")

    # 5. Download report
    print(f"\n5. Downloading markdown report for '{company_name}'...")
    response = requests.get(f"{BASE_URL}/report/{company_name}")
    if response.status_code == 200:
        report_filename = f"test_{company_name}_report.md"
        with open(report_filename, 'wb') as f:
            f.write(response.content)
        print(f"   [OK] Report saved to: {report_filename}")
    else:
        print(f"   [ERROR] Failed to download report: {response.status_code}")

    # 6. List all analyses
    print(f"\n6. Listing all analyses...")
    response = requests.get(f"{BASE_URL}/analyses")
    if response.status_code == 200:
        data = response.json()
        print(f"   [OK] Found {data['count']} analyses:")
        for analysis in data['analyses']:
            print(f"      - {analysis['company_name']}: {analysis['status']}")

    print("\n" + "=" * 70)
    print("API TEST COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    try:
        test_api()
    except requests.exceptions.ConnectionError:
        print("[ERROR] Cannot connect to API. Make sure it's running:")
        print("  uvicorn api.main:app --reload")
    except Exception as e:
        print(f"[ERROR] Test failed: {e}")
