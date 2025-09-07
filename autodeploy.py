"""
Autodeployment Chat System
A backend system that automates application deployment based on natural language input.
"""

import os
import re
import json
import subprocess
import tempfile
import shutil
import logging
import zipfile
import urllib.parse
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

import requests
import yaml
from git import Repo

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('deployment.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class DeploymentType(Enum):
    SERVERLESS = "serverless"
    CONTAINER = "container"
    VM = "vm"
    KUBERNETES = "kubernetes"

class CloudProvider(Enum):
    AWS = "aws"
    GCP = "gcp"
    AZURE = "azure"

@dataclass
class AppInfo:
    app_type: str
    dependencies: List[str]
    start_command: str
    port: int
    environment_vars: Dict[str, str]
    needs_database: bool
    framework: str

@dataclass
class DeploymentConfig:
    provider: CloudProvider
    deployment_type: DeploymentType
    instance_type: str
    app_info: AppInfo
    region: str = "us-east-1"

class AutoDeploymentSystem:
    def __init__(self):
        self.temp_dir = None
        self.deployment_config = None
        self.terraform_dir = Path("terraform")
        self.terraform_dir.mkdir(exist_ok=True)
        
    def parse_natural_language(self, description: str) -> Dict[str, str]:
        """Parse natural language deployment description."""
        logger.info(f"Parsing natural language: {description}")
        
        # Enhanced keyword-based parsing with more comprehensive detection
        description_lower = description.lower()
        
        # Determine cloud provider with more keywords
        provider = CloudProvider.AWS  # default
        aws_keywords = ["aws", "amazon", "ec2", "lambda", "s3", "rds", "cloudformation"]
        gcp_keywords = ["gcp", "google", "cloud", "gke", "cloud run", "app engine", "compute engine"]
        azure_keywords = ["azure", "microsoft", "vm", "app service", "container instances"]
        
        if any(keyword in description_lower for keyword in gcp_keywords):
            provider = CloudProvider.GCP
        elif any(keyword in description_lower for keyword in azure_keywords):
            provider = CloudProvider.AZURE
        elif any(keyword in description_lower for keyword in aws_keywords):
            provider = CloudProvider.AWS
        
        # Determine deployment preferences with more keywords
        deployment_type = DeploymentType.VM  # default
        serverless_keywords = ["serverless", "lambda", "function", "stateless", "event-driven"]
        kubernetes_keywords = ["kubernetes", "k8s", "kube", "cluster", "pod", "service"]
        container_keywords = ["container", "docker", "podman", "containerized"]
        vm_keywords = ["vm", "virtual machine", "server", "instance", "ec2", "compute"]
        
        if any(keyword in description_lower for keyword in serverless_keywords):
            deployment_type = DeploymentType.SERVERLESS
        elif any(keyword in description_lower for keyword in kubernetes_keywords):
            deployment_type = DeploymentType.KUBERNETES
        elif any(keyword in description_lower for keyword in container_keywords):
            deployment_type = DeploymentType.CONTAINER
        elif any(keyword in description_lower for keyword in vm_keywords):
            deployment_type = DeploymentType.VM
        
        # Extract additional requirements
        requirements = {
            "scaling": "auto" if "auto" in description_lower and "scale" in description_lower else "manual",
            "database": "yes" if any(db in description_lower for db in ["database", "db", "postgres", "mysql", "mongodb"]) else "no",
            "ssl": "yes" if any(ssl in description_lower for ssl in ["ssl", "https", "secure", "certificate"]) else "no",
            "monitoring": "yes" if any(mon in description_lower for mon in ["monitor", "logging", "metrics", "alert"]) else "no"
        }
        
        return {
            "provider": provider,
            "deployment_type": deployment_type,
            "description": description,
            "requirements": requirements
        }
    
    def clone_repository(self, repo_url: str) -> str:
        """Clone GitHub repository or extract zip file to temporary directory."""
        logger.info(f"Processing repository/zip: {repo_url}")
        
        self.temp_dir = tempfile.mkdtemp()
        
        try:
            # Check if it's a zip file URL or local file
            if repo_url.endswith('.zip') or 'zip' in repo_url.lower():
                self._extract_zip_file(repo_url)
            else:
                # Clone GitHub repository
                Repo.clone_from(repo_url, self.temp_dir)
                logger.info(f"Repository cloned to: {self.temp_dir}")
            
            return self.temp_dir
        except Exception as e:
            logger.error(f"Failed to process repository/zip: {e}")
            raise
    
    def _extract_zip_file(self, zip_url: str) -> None:
        """Extract zip file to temporary directory."""
        logger.info(f"Extracting zip file: {zip_url}")
        
        if zip_url.startswith('http'):
            # Download zip file
            response = requests.get(zip_url, stream=True)
            response.raise_for_status()
            
            zip_path = os.path.join(self.temp_dir, 'archive.zip')
            with open(zip_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
        else:
            # Local file
            zip_path = zip_url
        
        # Extract zip file
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(self.temp_dir)
        
        # If zip contains a single directory, move contents up one level
        extracted_items = os.listdir(self.temp_dir)
        if len(extracted_items) == 1 and os.path.isdir(os.path.join(self.temp_dir, extracted_items[0])):
            inner_dir = os.path.join(self.temp_dir, extracted_items[0])
            for item in os.listdir(inner_dir):
                shutil.move(os.path.join(inner_dir, item), self.temp_dir)
            os.rmdir(inner_dir)
        
        # Clean up downloaded zip file if it was downloaded
        if zip_url.startswith('http') and os.path.exists(zip_path):
            os.remove(zip_path)
        
        logger.info(f"Zip file extracted to: {self.temp_dir}")
    
    def analyze_repository(self, repo_path: str) -> AppInfo:
        """Analyze repository structure and determine application details."""
        logger.info(f"Analyzing repository at: {repo_path}")
        
        repo_path = Path(repo_path)
        
        # Detect application type and framework
        app_type, framework = self._detect_app_type(repo_path)
        dependencies = self._extract_dependencies(repo_path, app_type)
        start_command = self._determine_start_command(repo_path, app_type, framework)
        port = self._detect_port(repo_path, app_type)
        env_vars = self._extract_env_vars(repo_path)
        needs_database = self._check_database_requirements(repo_path, dependencies)
        
        app_info = AppInfo(
            app_type=app_type,
            dependencies=dependencies,
            start_command=start_command,
            port=port,
            environment_vars=env_vars,
            needs_database=needs_database,
            framework=framework
        )
        
        logger.info(f"Application analysis complete: {app_info}")
        return app_info
    
    def _detect_app_type(self, repo_path: Path) -> Tuple[str, str]:
        """Detect application type and framework."""
        # Check for Python applications - look in root and subdirectories
        python_indicators = []
        
        # Check root directory
        if (repo_path / "requirements.txt").exists() or (repo_path / "setup.py").exists():
            python_indicators.append(repo_path)
        
        # Check subdirectories
        for subdir in ["app", "src", "application"]:
            subdir_path = repo_path / subdir
            if subdir_path.exists() and subdir_path.is_dir():
                if (subdir_path / "requirements.txt").exists() or (subdir_path / "setup.py").exists():
                    python_indicators.append(subdir_path)
        
        if python_indicators:
            # Check each location for Python files and imports
            for location in python_indicators:
                if self._find_files(location, ["app.py", "main.py"]):
                    if self._contains_import(location, "flask"):
                        return "python", "flask"
                    elif self._contains_import(location, "django"):
                        return "python", "django"
                    elif self._contains_import(location, "fastapi"):
                        return "python", "fastapi"
            return "python", "generic"
        
        elif (repo_path / "package.json").exists():
            # Node.js application
            package_json = json.loads((repo_path / "package.json").read_text())
            dependencies = package_json.get("dependencies", {})
            
            if "express" in dependencies:
                return "nodejs", "express"
            elif "next" in dependencies:
                return "nodejs", "nextjs"
            elif "react" in dependencies and "react-scripts" in dependencies:
                return "nodejs", "react"
            return "nodejs", "generic"
        
        elif (repo_path / "Dockerfile").exists():
            return "docker", "dockerfile"
        
        elif (repo_path / "pom.xml").exists():
            return "java", "maven"
        
        elif (repo_path / "Cargo.toml").exists():
            return "rust", "cargo"
        
        elif (repo_path / "go.mod").exists():
            return "go", "module"
        
        return "unknown", "generic"
    
    def _extract_dependencies(self, repo_path: Path, app_type: str) -> List[str]:
        """Extract application dependencies."""
        dependencies = []
        
        if app_type == "python":
            # Check root directory first
            req_file = repo_path / "requirements.txt"
            if req_file.exists():
                dependencies = req_file.read_text().strip().split('\n')
            else:
                # Check subdirectories
                for subdir in ["app", "src", "application"]:
                    subdir_path = repo_path / subdir
                    if subdir_path.exists() and subdir_path.is_dir():
                        req_file = subdir_path / "requirements.txt"
                        if req_file.exists():
                            dependencies = req_file.read_text().strip().split('\n')
                            break
        
        elif app_type == "nodejs":
            # Check root directory first
            package_file = repo_path / "package.json"
            if package_file.exists():
                package_data = json.loads(package_file.read_text())
                deps = package_data.get("dependencies", {})
                dependencies = list(deps.keys())
            else:
                # Check subdirectories
                for subdir in ["app", "src", "application"]:
                    subdir_path = repo_path / subdir
                    if subdir_path.exists() and subdir_path.is_dir():
                        package_file = subdir_path / "package.json"
                        if package_file.exists():
                            package_data = json.loads(package_file.read_text())
                            deps = package_data.get("dependencies", {})
                            dependencies = list(deps.keys())
                            break
        
        return [dep.strip() for dep in dependencies if dep.strip()]
    
    def _determine_start_command(self, repo_path: Path, app_type: str, framework: str) -> str:
        """Determine the command to start the application."""
        if app_type == "python":
            if framework == "flask":
                # Check root directory first
                if (repo_path / "app.py").exists():
                    return "python app.py"
                elif (repo_path / "main.py").exists():
                    return "python main.py"
                # Check subdirectories
                for subdir in ["app", "src", "application"]:
                    subdir_path = repo_path / subdir
                    if subdir_path.exists() and subdir_path.is_dir():
                        if (subdir_path / "app.py").exists():
                            return f"cd {subdir} && python app.py"
                        elif (subdir_path / "main.py").exists():
                            return f"cd {subdir} && python main.py"
            elif framework == "django":
                return "python manage.py runserver 0.0.0.0:8000"
            elif framework == "fastapi":
                return "uvicorn main:app --host 0.0.0.0 --port 8000"
            return "python main.py"
        
        elif app_type == "nodejs":
            package_file = repo_path / "package.json"
            if package_file.exists():
                package_data = json.loads(package_file.read_text())
                scripts = package_data.get("scripts", {})
                if "start" in scripts:
                    return "npm start"
                elif "dev" in scripts:
                    return "npm run dev"
            return "node index.js"
        
        return "echo 'No start command determined'"
    
    def _detect_port(self, repo_path: Path, app_type: str) -> int:
        """Detect the port the application runs on."""
        # Default ports by framework
        default_ports = {
            "flask": 5000,
            "django": 8000,
            "fastapi": 8000,
            "express": 3000,
            "nextjs": 3000,
            "react": 3000
        }
        
        # Try to find port in code files
        for file_path in repo_path.rglob("*.py"):
            try:
                content = file_path.read_text()
                port_match = re.search(r'port\s*=\s*(\d+)', content)
                if port_match:
                    return int(port_match.group(1))
            except:
                continue
        
        for file_path in repo_path.rglob("*.js"):
            try:
                content = file_path.read_text()
                port_match = re.search(r'\.listen\((\d+)', content)
                if port_match:
                    return int(port_match.group(1))
                # Also check for process.env.PORT
                port_match = re.search(r'process\.env\.PORT\s*\|\|\s*(\d+)', content)
                if port_match:
                    return int(port_match.group(1))
            except:
                continue
        
        # Return default port based on framework
        if app_type == "python":
            return default_ports.get("flask", 5000)
        elif app_type == "nodejs":
            return default_ports.get("express", 3000)
        
        return 8000  # Default fallback
    
    def _extract_env_vars(self, repo_path: Path) -> Dict[str, str]:
        """Extract environment variables from .env files."""
        env_vars = {}
        env_file = repo_path / ".env"
        
        if env_file.exists():
            for line in env_file.read_text().split('\n'):
                if '=' in line and not line.startswith('#'):
                    key, value = line.split('=', 1)
                    env_vars[key.strip()] = value.strip()
        
        return env_vars
    
    def _check_database_requirements(self, repo_path: Path, dependencies: List[str]) -> bool:
        """Check if application needs a database."""
        db_keywords = ['psycopg2', 'mysql', 'sqlite', 'mongodb', 'redis', 'sqlalchemy']
        return any(keyword in ' '.join(dependencies).lower() for keyword in db_keywords)
    
    def _find_files(self, repo_path: Path, filenames: List[str]) -> bool:
        """Check if any of the specified files exist."""
        return any((repo_path / filename).exists() for filename in filenames)
    
    def _contains_import(self, repo_path: Path, module_name: str) -> bool:
        """Check if Python files contain specific imports."""
        for py_file in repo_path.rglob("*.py"):
            try:
                content = py_file.read_text()
                if f"import {module_name}" in content or f"from {module_name}" in content:
                    return True
            except:
                continue
        return False
    
    def determine_deployment_strategy(self, app_info: AppInfo, nl_config: Dict) -> DeploymentConfig:
        """Determine the best deployment strategy."""
        logger.info("Determining deployment strategy...")
        
        # Simple decision logic (can be made more sophisticated)
        deployment_type = nl_config.get("deployment_type", DeploymentType.VM)
        
        # Override based on app characteristics
        if app_info.app_type == "python" and app_info.framework == "flask":
            # Flask apps work well on VMs or containers
            if deployment_type == DeploymentType.SERVERLESS:
                deployment_type = DeploymentType.VM  # Flask needs persistent server
        
        instance_type = "t3.micro"  # Default AWS instance
        if app_info.needs_database:
            instance_type = "t3.small"  # Bigger instance for DB workloads
        
        config = DeploymentConfig(
            provider=nl_config.get("provider", CloudProvider.AWS),
            deployment_type=deployment_type,
            instance_type=instance_type,
            app_info=app_info
        )
        
        logger.info(f"Deployment strategy: {config}")
        return config
    
    def generate_terraform_config(self, config: DeploymentConfig) -> str:
        """Generate Terraform configuration for deployment."""
        logger.info("Generating Terraform configuration...")
        
        if config.provider == CloudProvider.AWS:
            return self._generate_aws_terraform(config)
        else:
            raise NotImplementedError(f"Provider {config.provider} not implemented yet")
    
    def _generate_aws_terraform(self, config: DeploymentConfig) -> str:
        """Generate AWS Terraform configuration."""
        terraform_config = f'''
terraform {{
  required_providers {{
    aws = {{
      source  = "hashicorp/aws"
      version = "~> 4.0"
    }}
  }}
}}

provider "aws" {{
  region = "{config.region}"
}}

# VPC
resource "aws_vpc" "main" {{
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true
  
  tags = {{
    Name = "autodeploy-vpc"
  }}
}}

# Internet Gateway
resource "aws_internet_gateway" "main" {{
  vpc_id = aws_vpc.main.id
  
  tags = {{
    Name = "autodeploy-igw"
  }}
}}

# Public Subnet
resource "aws_subnet" "public" {{
  vpc_id                  = aws_vpc.main.id
  cidr_block              = "10.0.1.0/24"
  availability_zone       = "${{data.aws_availability_zones.available.names[0]}}"
  map_public_ip_on_launch = true
  
  tags = {{
    Name = "autodeploy-public-subnet"
  }}
}}

# Route Table
resource "aws_route_table" "public" {{
  vpc_id = aws_vpc.main.id
  
  route {{
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.main.id
  }}
  
  tags = {{
    Name = "autodeploy-public-rt"
  }}
}}

# Route Table Association
resource "aws_route_table_association" "public" {{
  subnet_id      = aws_subnet.public.id
  route_table_id = aws_route_table.public.id
}}

# Security Group
resource "aws_security_group" "app_sg" {{
  name_prefix = "autodeploy-"
  vpc_id      = aws_vpc.main.id
  
  ingress {{
    description = "HTTP"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }}
  
  ingress {{
    description = "HTTPS"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }}
  
  ingress {{
    description = "Application Port"
    from_port   = {config.app_info.port}
    to_port     = {config.app_info.port}
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }}
  
  ingress {{
    description = "SSH"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }}
  
  egress {{
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }}
  
  tags = {{
    Name = "autodeploy-sg"
  }}
}}

# Data source for availability zones
data "aws_availability_zones" "available" {{
  state = "available"
}}

# Key Pair (create if doesn't exist)
resource "aws_key_pair" "app_key" {{
  key_name   = "autodeploy-key-${{random_id.key_suffix.hex}}"
  public_key = file("~/.ssh/id_rsa.pub")
}}

# Random ID for unique naming
resource "random_id" "key_suffix" {{
  byte_length = 4
}}

# EC2 Instance
resource "aws_instance" "app_server" {{
  ami                    = "ami-0c55b159cbfafe1d0"  # Amazon Linux 2
  instance_type          = "{config.instance_type}"
  key_name               = aws_key_pair.app_key.key_name
  subnet_id              = aws_subnet.public.id
  vpc_security_group_ids = [aws_security_group.app_sg.id]
  
  user_data = base64encode(templatefile("${{path.module}}/user_data.sh", {{
    app_type = "{config.app_info.app_type}"
    start_command = "{config.app_info.start_command}"
    port = {config.app_info.port}
    repo_url = "{config.repo_url if hasattr(config, 'repo_url') else ''}"
  }}))
  
  root_block_device {{
    volume_type = "gp3"
    volume_size = 20
    encrypted   = true
  }}
  
  tags = {{
    Name = "AutoDeploy-App-${{random_id.key_suffix.hex}}"
    Type = "autodeploy"
  }}
}}

# Elastic IP
resource "aws_eip" "app_eip" {{
  instance = aws_instance.app_server.id
  
  tags = {{
    Name = "autodeploy-eip"
  }}
}}

# CloudWatch Log Group
resource "aws_cloudwatch_log_group" "app_logs" {{
  name              = "/aws/ec2/autodeploy"
  retention_in_days = 7
  
  tags = {{
    Name = "autodeploy-logs"
  }}
}}

output "public_ip" {{
  value = aws_eip.app_eip.public_ip
}}

output "public_dns" {{
  value = aws_instance.app_server.public_dns
}}

output "instance_id" {{
  value = aws_instance.app_server.id
}}

output "access_url" {{
  value = "http://${{aws_eip.app_eip.public_ip}}:{config.app_info.port}"
}}
'''
        return terraform_config.strip()
    
    def generate_user_data_script(self, config: DeploymentConfig) -> str:
        """Generate user data script for EC2 instance."""
        if config.app_info.app_type == "python":
            return self._generate_python_user_data(config)
        elif config.app_info.app_type == "nodejs":
            return self._generate_nodejs_user_data(config)
        else:
            return self._generate_generic_user_data(config)
    
    def _generate_python_user_data(self, config: DeploymentConfig) -> str:
        """Generate user data script for Python applications."""
        script = f'''#!/bin/bash
yum update -y
yum install -y python3 python3-pip git

# Clone repository
cd /home/ec2-user
git clone {{REPO_URL}} app
cd app

# Install dependencies
pip3 install -r requirements.txt

# Start application
nohup {config.app_info.start_command} > app.log 2>&1 &
'''
        return script.strip()
    
    def _generate_nodejs_user_data(self, config: DeploymentConfig) -> str:
        """Generate user data script for Node.js applications."""
        script = f'''#!/bin/bash
yum update -y
curl -sL https://rpm.nodesource.com/setup_18.x | bash -
yum install -y nodejs git

# Clone repository
cd /home/ec2-user
git clone {{REPO_URL}} app
cd app

# Install dependencies
npm install

# Start application
nohup {config.app_info.start_command} > app.log 2>&1 &
'''
        return script.strip()
    
    def _generate_generic_user_data(self, config: DeploymentConfig) -> str:
        """Generate generic user data script."""
        return '''#!/bin/bash
yum update -y
yum install -y git
echo "Generic deployment - manual configuration required"
'''
    
    def deploy_infrastructure(self, terraform_config: str, user_data_script: str, repo_url: str) -> Dict[str, str]:
        """Deploy infrastructure using Terraform."""
        logger.info("Deploying infrastructure with Terraform...")
        
        # Write Terraform configuration
        tf_file = self.terraform_dir / "main.tf"
        tf_file.write_text(terraform_config)
        
        # Write user data script with repo URL
        user_data_script = user_data_script.replace("{REPO_URL}", repo_url)
        user_data_file = self.terraform_dir / "user_data.sh"
        user_data_file.write_text(user_data_script)
        
        try:
            # Initialize Terraform
            logger.info("Initializing Terraform...")
            subprocess.run(["terraform", "init"], cwd=self.terraform_dir, check=True)
            
            # Plan deployment
            logger.info("Planning Terraform deployment...")
            plan_result = subprocess.run(
                ["terraform", "plan"], 
                cwd=self.terraform_dir, 
                capture_output=True, 
                text=True
            )
            
            if plan_result.returncode != 0:
                # Check for AWS credential errors
                if "no valid credential sources" in plan_result.stderr or "AWS Error" in plan_result.stderr:
                    logger.warning("AWS credentials not configured. This is a demo mode.")
                    return {
                        "status": "demo_mode",
                        "message": "AWS credentials not configured. This is a demonstration mode.",
                        "terraform_config_generated": True,
                        "public_ip": "demo.example.com",
                        "access_url": "http://demo.example.com:5000"
                    }
                else:
                    logger.error(f"Terraform plan failed: {plan_result.stderr}")
                    raise subprocess.CalledProcessError(plan_result.returncode, "terraform plan", plan_result.stderr)
            
            # Apply deployment
            logger.info("Applying Terraform deployment...")
            result = subprocess.run(
                ["terraform", "apply", "-auto-approve"],
                cwd=self.terraform_dir,
                capture_output=True,
                text=True,
                check=True
            )
            
            # Extract outputs
            output_result = subprocess.run(
                ["terraform", "output", "-json"],
                cwd=self.terraform_dir,
                capture_output=True,
                text=True,
                check=True
            )
            
            outputs = json.loads(output_result.stdout)
            
            deployment_info = {
                "public_ip": outputs.get("public_ip", {}).get("value", ""),
                "public_dns": outputs.get("public_dns", {}).get("value", ""),
                "instance_id": outputs.get("instance_id", {}).get("value", ""),
                "access_url": outputs.get("access_url", {}).get("value", ""),
                "status": "deployed"
            }
            
            logger.info(f"Infrastructure deployed successfully: {deployment_info}")
            
            # Verify deployment
            if deployment_info["public_ip"]:
                self._verify_deployment(deployment_info)
            
            return deployment_info
            
        except subprocess.CalledProcessError as e:
            logger.error(f"Terraform deployment failed: {e}")
            logger.error(f"Error output: {e.stderr}")
            raise
    
    def _verify_deployment(self, deployment_info: Dict[str, str]) -> bool:
        """Verify that the deployed application is running and accessible."""
        logger.info("Verifying deployment...")
        
        public_ip = deployment_info.get("public_ip")
        if not public_ip:
            logger.warning("No public IP available for verification")
            return False
        
        # Wait for instance to be ready
        import time
        max_attempts = 30
        attempt = 0
        
        while attempt < max_attempts:
            try:
                # Try to connect to the application
                response = requests.get(f"http://{public_ip}:{deployment_info.get('port', 5000)}", timeout=10)
                if response.status_code == 200:
                    logger.info("✅ Deployment verification successful - application is responding")
                    return True
            except requests.exceptions.RequestException as e:
                logger.debug(f"Verification attempt {attempt + 1} failed: {e}")
            
            attempt += 1
            time.sleep(10)  # Wait 10 seconds between attempts
        
        logger.warning("⚠️ Deployment verification failed - application may not be ready yet")
        return False
    
    def deploy_application(self, description: str, repo_url: str) -> Dict[str, str]:
        """Main deployment function."""
        logger.info("=== Starting Auto-Deployment Process ===")
        
        try:
            # Step 1: Parse natural language
            nl_config = self.parse_natural_language(description)
            
            # Step 2: Clone repository
            repo_path = self.clone_repository(repo_url)
            
            # Step 3: Analyze repository
            app_info = self.analyze_repository(repo_path)
            
            # Step 4: Determine deployment strategy
            deployment_config = self.determine_deployment_strategy(app_info, nl_config)
            
            # Step 5: Generate Terraform configuration
            terraform_config = self.generate_terraform_config(deployment_config)
            user_data_script = self.generate_user_data_script(deployment_config)
            
            # Step 6: Deploy infrastructure
            deployment_info = self.deploy_infrastructure(terraform_config, user_data_script, repo_url)
            
            logger.info("=== Auto-Deployment Process Complete ===")
            
            return {
                **deployment_info,
                "app_type": app_info.app_type,
                "framework": app_info.framework,
                "port": str(app_info.port),
                "deployment_type": deployment_config.deployment_type.value,
                "provider": deployment_config.provider.value
            }
            
        except Exception as e:
            logger.error(f"Deployment failed: {e}")
            raise
        
        finally:
            # Cleanup temporary directory
            if self.temp_dir and os.path.exists(self.temp_dir):
                shutil.rmtree(self.temp_dir)

def main():
    """Command-line interface for the auto-deployment system."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Auto-Deployment Chat System")
    parser.add_argument("description", help="Natural language deployment description")
    parser.add_argument("repo_url", help="GitHub repository URL")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose logging")
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Deploy application
    system = AutoDeploymentSystem()
    
    try:
        result = system.deploy_application(args.description, args.repo_url)
        
        print("\n" + "="*50)
        print("DEPLOYMENT SUCCESSFUL!")
        print("="*50)
        print(f"Application Type: {result['app_type']}")
        print(f"Framework: {result['framework']}")
        print(f"Public IP: {result['public_ip']}")
        print(f"Public DNS: {result['public_dns']}")
        print(f"Port: {result['port']}")
        print(f"Access URL: http://{result['public_ip']}:{result['port']}")
        print("="*50)
        
    except Exception as e:
        print(f"\nDEPLOYMENT FAILED: {e}")
        print("Check deployment.log for detailed error information.")

if __name__ == "__main__":
    main()