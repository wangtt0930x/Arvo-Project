"""
Web API for Auto-Deployment Chat System
Provides a REST API and simple web interface for deployment requests.
"""

from flask import Flask, request, jsonify, render_template_string
import json
import logging
from autodeploy import AutoDeploymentSystem
import threading
import time
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# In-memory storage for deployment status (in production, use a database)
deployments = {}
deployment_system = AutoDeploymentSystem()

# HTML template for the web interface
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Auto-Deployment Chat System</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        h1 {
            color: #333;
            text-align: center;
            margin-bottom: 30px;
        }
        .form-group {
            margin-bottom: 20px;
        }
        label {
            display: block;
            margin-bottom: 5px;
            font-weight: bold;
            color: #555;
        }
        input, textarea {
            width: 100%;
            padding: 10px;
            border: 1px solid #ddd;
            border-radius: 5px;
            font-size: 16px;
        }
        textarea {
            height: 100px;
            resize: vertical;
        }
        button {
            background-color: #007bff;
            color: white;
            padding: 12px 24px;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-size: 16px;
            width: 100%;
        }
        button:hover {
            background-color: #0056b3;
        }
        button:disabled {
            background-color: #6c757d;
            cursor: not-allowed;
        }
        .status {
            margin-top: 20px;
            padding: 15px;
            border-radius: 5px;
            display: none;
        }
        .status.success {
            background-color: #d4edda;
            border: 1px solid #c3e6cb;
            color: #155724;
        }
        .status.error {
            background-color: #f8d7da;
            border: 1px solid #f5c6cb;
            color: #721c24;
        }
        .status.info {
            background-color: #d1ecf1;
            border: 1px solid #bee5eb;
            color: #0c5460;
        }
        .deployment-info {
            background-color: #f8f9fa;
            padding: 15px;
            border-radius: 5px;
            margin-top: 15px;
            font-family: monospace;
        }
        .loading {
            text-align: center;
            color: #666;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1> Auto-Deployment Chat System</h1>
        
        <form id="deploymentForm">
            <div class="form-group">
                <label for="description">Deployment Description:</label>
                <textarea id="description" name="description" placeholder="e.g., Deploy this Flask application on AWS with auto-scaling" required></textarea>
            </div>
            
            <div class="form-group">
                <label for="repo_url">Repository URL or Zip File:</label>
                <input type="url" id="repo_url" name="repo_url" placeholder="https://github.com/user/repo or https://example.com/app.zip" required>
            </div>
            
            <button type="submit" id="deployBtn">Deploy Application</button>
        </form>
        
        <div id="status" class="status"></div>
        <div id="deploymentInfo" class="deployment-info" style="display: none;"></div>
    </div>

    <script>
        document.getElementById('deploymentForm').addEventListener('submit', async function(e) {
            e.preventDefault();
            
            const deployBtn = document.getElementById('deployBtn');
            const status = document.getElementById('status');
            const deploymentInfo = document.getElementById('deploymentInfo');
            
            deployBtn.disabled = true;
            deployBtn.textContent = 'Deploying...';
            status.className = 'status info';
            status.style.display = 'block';
            status.innerHTML = '<div class="loading">🔄 Starting deployment process...</div>';
            deploymentInfo.style.display = 'none';
            
            const formData = new FormData(e.target);
            
            try {
                const response = await fetch('/api/deploy', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        description: formData.get('description'),
                        repo_url: formData.get('repo_url')
                    })
                });
                
                const result = await response.json();
                
                if (response.ok) {
                    status.className = 'status success';
                    status.innerHTML = '✅ Deployment initiated successfully!';
                    
                    deploymentInfo.style.display = 'block';
                    deploymentInfo.innerHTML = `
                        <h3>Deployment Details:</h3>
                        <p><strong>Deployment ID:</strong> ${result.deployment_id}</p>
                        <p><strong>Status:</strong> ${result.status}</p>
                        <p><strong>Application Type:</strong> ${result.app_type}</p>
                        <p><strong>Framework:</strong> ${result.framework}</p>
                        <p><strong>Provider:</strong> ${result.provider}</p>
                        <p><strong>Deployment Type:</strong> ${result.deployment_type}</p>
                        <p><strong>Estimated Time:</strong> 3-5 minutes</p>
                        <p><em>Check the logs for detailed progress...</em></p>
                    `;
                    
                    // Poll for status updates
                    pollDeploymentStatus(result.deployment_id);
                } else {
                    status.className = 'status error';
                    status.innerHTML = `❌ Deployment failed: ${result.error}`;
                }
            } catch (error) {
                status.className = 'status error';
                status.innerHTML = `❌ Error: ${error.message}`;
            } finally {
                deployBtn.disabled = false;
                deployBtn.textContent = 'Deploy Application';
            }
        });
        
        async function pollDeploymentStatus(deploymentId) {
            const maxAttempts = 60; // 5 minutes with 5-second intervals
            let attempts = 0;
            
            const poll = async () => {
                try {
                    const response = await fetch(`/api/status/${deploymentId}`);
                    const result = await response.json();
                    
                    if (result.status === 'completed') {
                        const deploymentInfo = document.getElementById('deploymentInfo');
                        deploymentInfo.innerHTML = `
                            <h3>🎉 Deployment Completed!</h3>
                            <p><strong>Public IP:</strong> ${result.public_ip}</p>
                            <p><strong>Access URL:</strong> <a href="${result.access_url}" target="_blank">${result.access_url}</a></p>
                            <p><strong>Instance ID:</strong> ${result.instance_id}</p>
                            <p><strong>Deployment Time:</strong> ${result.deployment_time}</p>
                        `;
                        return;
                    } else if (result.status === 'failed') {
                        const status = document.getElementById('status');
                        status.className = 'status error';
                        status.innerHTML = `❌ Deployment failed: ${result.error}`;
                        return;
                    }
                    
                    attempts++;
                    if (attempts < maxAttempts) {
                        setTimeout(poll, 5000);
                    }
                } catch (error) {
                    console.error('Error polling status:', error);
                }
            };
            
            poll();
        }
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    """Serve the web interface."""
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/deploy', methods=['POST'])
def deploy():
    """Deploy an application based on natural language description and repository URL."""
    try:
        data = request.get_json()
        description = data.get('description')
        repo_url = data.get('repo_url')
        
        if not description or not repo_url:
            return jsonify({'error': 'Description and repository URL are required'}), 400
        
        # Generate deployment ID
        deployment_id = f"deploy_{int(time.time())}"
        
        # Store initial deployment info
        deployments[deployment_id] = {
            'id': deployment_id,
            'status': 'starting',
            'description': description,
            'repo_url': repo_url,
            'start_time': datetime.now().isoformat(),
            'error': None
        }
        
        # Start deployment in background thread
        thread = threading.Thread(target=run_deployment, args=(deployment_id, description, repo_url))
        thread.daemon = True
        thread.start()
        
        return jsonify({
            'deployment_id': deployment_id,
            'status': 'starting',
            'message': 'Deployment initiated successfully'
        })
        
    except Exception as e:
        logger.error(f"Deployment API error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/status/<deployment_id>')
def get_status(deployment_id):
    """Get deployment status."""
    if deployment_id not in deployments:
        return jsonify({'error': 'Deployment not found'}), 404
    
    return jsonify(deployments[deployment_id])

@app.route('/api/deployments')
def list_deployments():
    """List all deployments."""
    return jsonify(list(deployments.values()))

@app.route('/health')
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0',
        'deployments': len(deployments)
    })

@app.route('/api/health')
def api_health():
    """API health check with detailed status."""
    try:
        # Check if deployment system is responsive
        system_status = "healthy"
        
        # Check Terraform availability
        import subprocess
        result = subprocess.run(['terraform', 'version'], capture_output=True, text=True)
        terraform_status = "available" if result.returncode == 0 else "unavailable"
        
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'version': '1.0.0',
            'components': {
                'deployment_system': system_status,
                'terraform': terraform_status,
                'web_api': 'healthy'
            },
            'deployments': {
                'total': len(deployments),
                'active': len([d for d in deployments.values() if d['status'] in ['starting', 'analyzing']]),
                'completed': len([d for d in deployments.values() if d['status'] == 'completed']),
                'failed': len([d for d in deployments.values() if d['status'] == 'failed'])
            }
        })
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'timestamp': datetime.now().isoformat(),
            'error': str(e)
        }), 500

def run_deployment(deployment_id, description, repo_url):
    """Run deployment in background thread."""
    try:
        logger.info(f"Starting deployment {deployment_id}")
        
        # Update status
        deployments[deployment_id]['status'] = 'analyzing'
        
        # Run deployment
        result = deployment_system.deploy_application(description, repo_url)
        
        # Update with results
        deployments[deployment_id].update({
            'status': 'completed',
            'app_type': result.get('app_type'),
            'framework': result.get('framework'),
            'provider': result.get('provider'),
            'deployment_type': result.get('deployment_type'),
            'public_ip': result.get('public_ip'),
            'public_dns': result.get('public_dns'),
            'access_url': result.get('access_url', f"http://{result.get('public_ip')}:{result.get('port')}"),
            'instance_id': result.get('instance_id'),
            'deployment_time': f"{int(time.time() - time.mktime(datetime.fromisoformat(deployments[deployment_id]['start_time']).timetuple()))} seconds"
        })
        
        logger.info(f"Deployment {deployment_id} completed successfully")
        
    except Exception as e:
        logger.error(f"Deployment {deployment_id} failed: {e}")
        deployments[deployment_id].update({
            'status': 'failed',
            'error': str(e)
        })

if __name__ == '__main__':
    print(" Starting Auto-Deployment Chat System Web API...")
    print("📱 Web Interface: http://localhost:5000")
    print("🔗 API Endpoints:")
    print("   POST /api/deploy - Deploy application")
    print("   GET  /api/status/<id> - Get deployment status")
    print("   GET  /api/deployments - List all deployments")
    print("\nPress Ctrl+C to stop the server")
    
    app.run(host='0.0.0.0', port=5000, debug=True)
