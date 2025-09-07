#!/bin/bash

# Auto-Deployment Chat System - Deployment Script
# This script helps deploy the system using Docker

set -e

echo "🚀 Auto-Deployment Chat System - Deployment Script"
echo "=================================================="

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Check for required environment variables
if [ -z "$AWS_ACCESS_KEY_ID" ] || [ -z "$AWS_SECRET_ACCESS_KEY" ]; then
    echo "⚠️  AWS credentials not set. Please set the following environment variables:"
    echo "   export AWS_ACCESS_KEY_ID=your_access_key"
    echo "   export AWS_SECRET_ACCESS_KEY=your_secret_key"
    echo "   export AWS_REGION=us-east-1  # optional, defaults to us-east-1"
    exit 1
fi

# Set default region if not provided
export AWS_REGION=${AWS_REGION:-us-east-1}

echo "✅ Prerequisites check passed"
echo "📋 Configuration:"
echo "   AWS Region: $AWS_REGION"
echo "   AWS Access Key: ${AWS_ACCESS_KEY_ID:0:8}..."
echo ""

# Create necessary directories
mkdir -p terraform logs ssl

# Check if SSH key exists
if [ ! -f ~/.ssh/id_rsa.pub ]; then
    echo "⚠️  SSH public key not found at ~/.ssh/id_rsa.pub"
    echo "   Generating new SSH key pair..."
    ssh-keygen -t rsa -b 4096 -f ~/.ssh/id_rsa -N "" -C "autodeploy@$(hostname)"
    echo "✅ SSH key pair generated"
fi

# Build and start the application
echo "🔨 Building Docker image..."
docker-compose build

echo "🚀 Starting Auto-Deployment Chat System..."
docker-compose up -d

# Wait for the service to be ready
echo "⏳ Waiting for service to be ready..."
sleep 10

# Check if the service is running
if curl -f http://localhost:5000/health > /dev/null 2>&1; then
    echo "✅ Service is running successfully!"
    echo ""
    echo "🌐 Access the web interface at: http://localhost:5000"
    echo "🔗 API documentation: http://localhost:5000/api/health"
    echo ""
    echo "📊 Service status:"
    curl -s http://localhost:5000/api/health | python -m json.tool
    echo ""
    echo "🎉 Deployment completed successfully!"
    echo ""
    echo "To stop the service, run: docker-compose down"
    echo "To view logs, run: docker-compose logs -f"
else
    echo "❌ Service failed to start. Check logs with: docker-compose logs"
    exit 1
fi
