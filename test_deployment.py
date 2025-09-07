#!/usr/bin/env python3
"""
Fixed Test Script for Auto-Deployment System
Uses valid GitHub repository URLs for testing.
"""

import sys
import time
import logging
from autodeploy import AutoDeploymentSystem

# Configure logging for tests
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - TEST - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class DeploymentTester:
    def __init__(self):
        self.system = AutoDeploymentSystem()
    
    def test_analysis_only(self):
        """Test repository analysis function (without deployment)"""
        logger.info("🔍 Testing repository analysis...")
        
        # Use valid full repository URLs
        test_repos = [
            {
                'name': 'Hello World Flask App',
                'url': 'https://github.com/Arvo-AI/hello_world'
            },
            {
                'name': 'Simple Flask App',
                'url': 'https://github.com/pallets/flask' 
            },
            {
                'name': 'Express.js Repository',
                'url': 'https://github.com/expressjs/express'  
            }
        ]
        
        for repo in test_repos:
            try:
                logger.info(f"\n--- Analyzing repository: {repo['name']} ---")
                logger.info(f"URL: {repo['url']}")
                
                # Clone and analyze
                repo_path = self.system.clone_repository(repo['url'])
                app_info = self.system.analyze_repository(repo_path)
                
                logger.info(f"✅ Analysis succeeded!")
                logger.info(f"  Application type: {app_info.app_type}")
                logger.info(f"  Framework: {app_info.framework}")
                logger.info(f"  Start command: {app_info.start_command}")
                logger.info(f"  Port: {app_info.port}")
                logger.info(f"  Dependency count: {len(app_info.dependencies)}")
                logger.info(f"  Needs database: {app_info.needs_database}")
                
                if app_info.dependencies:
                    logger.info(f"  Main dependencies: {app_info.dependencies[:5]}")  # Show first 5
                
                # Clean up temporary directory
                import shutil
                import os
                if self.system.temp_dir and os.path.exists(self.system.temp_dir):
                    shutil.rmtree(self.system.temp_dir)
                
            except Exception as e:
                logger.error(f"❌ Analysis failed: {e}")
    
    def test_single_repo(self, repo_url):
        """Test single repository analysis"""
        try:
            logger.info(f"Analyzing repository: {repo_url}")
            
            repo_path = self.system.clone_repository(repo_url)
            app_info = self.system.analyze_repository(repo_path)
            
            print("\n" + "="*50)
            print("Repository Analysis Result")
            print("="*50)
            print(f"Application type: {app_info.app_type}")
            print(f"Framework: {app_info.framework}")
            print(f"Start command: {app_info.start_command}")
            print(f"Port: {app_info.port}")
            print(f"Needs database: {app_info.needs_database}")
            print(f"Environment variables: {len(app_info.environment_vars)} found")
            
            if app_info.dependencies:
                print(f"Dependencies ({len(app_info.dependencies)} total):")
                for dep in app_info.dependencies[:10]:  # Show first 10
                    print(f"  - {dep}")
                if len(app_info.dependencies) > 10:
                    print(f"  ... {len(app_info.dependencies) - 10} more")
            
            print("="*50)
            
            # Clean up
            import shutil
            import os
            if self.system.temp_dir and os.path.exists(self.system.temp_dir):
                shutil.rmtree(self.system.temp_dir)
                
        except Exception as e:
            print(f"Analysis failed: {e}")

def main():
    """Main test function"""
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python test_fixed.py analyze              # Test multiple repositories")
        print("  python test_fixed.py single <repo_url>    # Test a single repository")
        print("\nExample:")
        print("  python test_fixed.py single https://github.com/Arvo-AI/hello_world")
        return
    
    command = sys.argv[1].lower()
    tester = DeploymentTester()
    
    if command == 'analyze':
        tester.test_analysis_only()
    
    elif command == 'single':
        if len(sys.argv) < 3:
            print("Please provide a repository URL")
            print("Example: python test_fixed.py single https://github.com/Arvo-AI/hello_world")
            return
        
        repo_url = sys.argv[2]
        tester.test_single_repo(repo_url)
    
    else:
        print(f"Unknown command: {command}")

if __name__ == "__main__":
    main()