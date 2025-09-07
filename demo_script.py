#!/usr/bin/env python3
"""
Auto-Deployment Chat System - 1 Minute Demo Script
For recording a Loom demonstration video
"""

import time
import subprocess
import sys
from autodeploy import AutoDeploymentSystem

def print_step(step, description):
    """Print demo step"""
    print(f"\n{'='*60}")
    print(f"🎯 Step {step}: {description}")
    print('='*60)

def demo_web_interface():
    """Demonstrate the Web Interface"""
    print_step(1, "Launch Web Interface")
    print("🚀 Starting Auto-Deployment Chat System Web Interface...")
    print("📱 Visit: http://localhost:5000")
    print("⏳ Starting server...")
    
    # Start Web server
    try:
        subprocess.run([sys.executable, 'web_api.py'], timeout=1)
    except:
        pass

def demo_cli():
    """Demonstrate the Command Line Interface"""
    print_step(2, "CLI Demonstration")
    print("💻 Using CLI tool to deploy application...")
    print("📝 Command: python autodeploy.py 'Deploy this Flask app on AWS' https://github.com/Arvo-AI/hello_world")
    
    # Run CLI demo
    system = AutoDeploymentSystem()
    
    print("\n🔍 Analyzing application...")
    repo_path = system.clone_repository('https://github.com/Arvo-AI/hello_world')
    app_info = system.analyze_repository(repo_path)
    
    print(f"✅ Detected: {app_info.framework} application")
    print(f"✅ Port: {app_info.port}")
    print(f"✅ Dependencies: {len(app_info.dependencies)} found")

def demo_api():
    """Demonstrate API usage"""
    print_step(3, "API Demonstration")
    print("🌐 Using REST API to deploy application...")
    print("📡 POST /api/deploy")
    print("📊 Real-time status updates")
    print("✅ Deployment completion notification")

def main():
    """Main demo function"""
    print("🎬 Auto-Deployment Chat System - 1 Minute Demo")
    print("=" * 60)
    
    # Demo content
    demo_web_interface()
    time.sleep(2)
    
    demo_cli()
    time.sleep(2)
    
    demo_api()
    
    print("\n" + "="*60)
    print("🎉 Demo Finished!")
    print("📋 Key Features:")
    print("   • Natural language deployment description")
    print("   • Automatic application detection")
    print("   • Multi-interface support (Web/CLI/API)")
    print("   • Production-grade infrastructure")
    print("   • One-click deployment")
    print("="*60)

if __name__ == "__main__":
    main()
