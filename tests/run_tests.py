"""
Test runner for Pull Request Bot
"""
import os
import sys
import subprocess
import tempfile

# Add the bot directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from tests.test_config import get_test_config, create_test_files, create_test_event


def run_unit_tests():
    """Run all unit tests"""
    print("🧪 Running Pull Request Bot Unit Tests...")
    
    # Create temporary directory for test files
    temp_dir = tempfile.mkdtemp()
    
    try:
        # Set up test environment
        os.environ.update(get_test_config())
        
        # Create test files
        test_files = create_test_files(temp_dir)
        print(f"📁 Created test files: {[os.path.basename(f) for f in test_files]}")
        
        # Run unit tests
        test_result = subprocess.run([
            sys.executable, '-m', 'unittest', 
            'tests.test_bot',
            '-v'
        ], 
        capture_output=True, 
        text=True,
        cwd=os.path.dirname(os.path.dirname(__file__))
        )
        
        print("📊 Unit Test Results:")
        print(test_result.stdout)
        
        if test_result.stderr:
            print("❌ Unit Test Errors:")
            print(test_result.stderr)
        
        print(f"✅ Unit tests completed with exit code: {test_result.returncode}")
        return test_result.returncode == 0
        
    finally:
        # Clean up
        import shutil
        shutil.rmtree(temp_dir, ignore_errors=True)


def run_integration_tests():
    """Run integration tests with mocked environment"""
    print("🔗 Running Pull Request Bot Integration Tests...")
    
    # Create temporary directory for test files
    temp_dir = tempfile.mkdtemp()
    
    try:
        # Set up test environment
        os.environ.update(get_test_config())
        
        # Create test files and event
        test_files = create_test_files(temp_dir)
        event_path = create_test_event(temp_dir)
        
        print(f"📁 Created test files: {[os.path.basename(f) for f in test_files]}")
        print(f"📄 Created test event: {os.path.basename(event_path)}")
        
        # Run integration tests
        test_result = subprocess.run([
            sys.executable, '-m', 'unittest', 
            'tests.test_integration',
            '-v'
        ], 
        capture_output=True, 
        text=True,
        cwd=os.path.dirname(os.path.dirname(__file__))
        )
        
        print("📊 Integration Test Results:")
        print(test_result.stdout)
        
        if test_result.stderr:
            print("❌ Integration Test Errors:")
            print(test_result.stderr)
        
        print(f"✅ Integration tests completed with exit code: {test_result.returncode}")
        return test_result.returncode == 0
        
    finally:
        # Clean up
        import shutil
        shutil.rmtree(temp_dir, ignore_errors=True)


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Run Pull Request Bot tests')
    parser.add_argument('--type', choices=['unit', 'integration', 'all'], 
                       default='all', help='Type of tests to run')
    
    args = parser.parse_args()
    
    if args.type in ['unit', 'all']:
        unit_success = run_unit_tests()
    
    if args.type in ['integration', 'all']:
        integration_success = run_integration_tests()
    
    if args.type == 'all':
        if unit_success and integration_success:
            print("🎉 All tests passed!")
            sys.exit(0)
        else:
            print("❌ Some tests failed!")
            sys.exit(1)
