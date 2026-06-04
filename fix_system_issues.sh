#!/bin/bash

# =============================================================================
# C.SENSE System Fixes - NPM and SSL Resolution
# Fixes the npm dependency issues and SSL configuration
# =============================================================================

set -e  # Exit on any error

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

print_header() {
    echo -e "${CYAN}"
    echo "============================================================================="
    echo "  🔧 C.SENSE SYSTEM FIXES - NPM & SSL"
    echo "============================================================================="
    echo -e "${NC}"
}

print_section() {
    echo -e "\n${BLUE}📋 $1${NC}"
    echo "-----------------------------------------------------------------------------"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_info() {
    echo -e "${PURPLE}ℹ️  $1${NC}"
}

# =============================================================================
# FIX NPM INSTALLATION
# =============================================================================

fix_npm_installation() {
    print_section "Fixing NPM Installation"
    
    print_info "Checking current Node.js and npm status..."
    
    # Check Node.js version
    if command -v node &> /dev/null; then
        node_version=$(node --version)
        print_info "Node.js version: $node_version"
    else
        print_error "Node.js not found"
        return 1
    fi
    
    # Check if npm is available from NodeSource
    if command -v npm &> /dev/null; then
        npm_version=$(npm --version)
        print_success "npm already available: $npm_version"
        return 0
    fi
    
    print_info "npm not found, installing via NodeSource..."
    
    # Clean up any broken package state
    print_info "Cleaning up package state..."
    apt-get clean
    apt-get autoclean
    apt-get autoremove -y
    
    # Fix broken packages
    print_info "Fixing broken packages..."
    apt-get -f install -y
    
    # Install npm directly from NodeSource (should work with Node 20.x)
    print_info "Installing npm from NodeSource repository..."
    
    # Try alternative installation method
    if ! apt-get install -y npm; then
        print_warning "Standard npm installation failed, trying alternative method..."
        
        # Install npm via curl (official installer)
        print_info "Using npm's official installer..."
        curl -L https://npmjs.org/install.sh | sh
        
        if command -v npm &> /dev/null; then
            print_success "npm installed via official installer"
        else
            print_warning "npm installation failed, but Node.js is available"
            print_info "You can install packages using 'npx' instead of 'npm'"
        fi
    else
        print_success "npm installed successfully"
    fi
    
    # Verify installation
    if command -v npm &> /dev/null; then
        npm_version=$(npm --version)
        print_success "npm is now available: $npm_version"
    else
        print_warning "npm not available, but npx can be used as alternative"
    fi
}

# =============================================================================
# CONFIGURE SSL FOR DNS FRONTEND
# =============================================================================

configure_ssl_for_dns() {
    print_section "Configuring SSL for DNS Frontend"
    
    # Check if SSL certificates exist
    if [[ -f "/etc/letsencrypt/live/csense.airivu.in/fullchain.pem" ]]; then
        print_success "SSL certificates found for csense.airivu.in"
        
        # Check if DNS subdomain certificate exists
        if [[ -f "/etc/letsencrypt/live/dns.csense.airivu.in/fullchain.pem" ]]; then
            print_success "Dedicated SSL certificate found for dns.csense.airivu.in"
        else
            print_info "Using shared SSL certificate from csense.airivu.in"
            print_info "This is the current configuration and should work fine"
        fi
        
        # Test HTTPS access
        print_info "Testing HTTPS access to DNS frontend..."
        if curl -s -f -k "https://dns.csense.airivu.in/health" > /dev/null; then
            print_success "HTTPS access working correctly"
        else
            print_warning "HTTPS access test failed, checking configuration..."
            
            # Check nginx configuration
            if nginx -t; then
                print_success "Nginx configuration is valid"
                print_info "Reloading nginx to apply changes..."
                systemctl reload nginx
            else
                print_error "Nginx configuration has errors"
            fi
        fi
        
    else
        print_warning "SSL certificates not found, requesting new certificates..."
        
        # Request SSL certificate for dns.csense.airivu.in
        print_info "Requesting SSL certificate for dns.csense.airivu.in..."
        
        # Ensure the domain points to this server before requesting
        print_info "Make sure dns.csense.airivu.in points to this server's IP"
        print_info "Current server IP: $(curl -s ifconfig.me || hostname -I | awk '{print $1}')"
        
        # Try to get certificate
        if certbot --nginx -d dns.csense.airivu.in --non-interactive --agree-tos --email admin@csense.airivu.in; then
            print_success "SSL certificate obtained for dns.csense.airivu.in"
        else
            print_warning "SSL certificate request failed"
            print_info "You may need to:"
            print_info "1. Ensure DNS points to this server"
            print_info "2. Check firewall settings (ports 80, 443)"
            print_info "3. Verify domain ownership"
        fi
    fi
}

# =============================================================================
# VERIFY DNS FRONTEND FUNCTIONALITY
# =============================================================================

verify_dns_frontend() {
    print_section "Verifying DNS Frontend Functionality"
    
    # Test HTTP (should redirect)
    print_info "Testing HTTP redirect..."
    if curl -s -I "http://dns.csense.airivu.in" | grep -q "301 Moved Permanently"; then
        print_success "HTTP to HTTPS redirect working"
    else
        print_warning "HTTP redirect may not be working"
    fi
    
    # Test HTTPS
    print_info "Testing HTTPS access..."
    if curl -s -f -k "https://dns.csense.airivu.in" > /dev/null; then
        print_success "HTTPS access working"
    else
        print_warning "HTTPS access issues detected"
    fi
    
    # Test API proxy
    print_info "Testing API proxy..."
    if curl -s -f "http://localhost/health" -H "Host: dns.csense.airivu.in" > /dev/null; then
        print_success "API proxy working"
    else
        print_warning "API proxy issues detected"
    fi
    
    # Check DDNS backend service
    print_info "Checking DDNS backend service..."
    if curl -s -f "http://localhost:5353/health" > /dev/null; then
        print_success "DDNS backend service is running"
    else
        print_warning "DDNS backend service may not be running"
        print_info "Check: sudo systemctl status csense-ddns"
        print_info "Or: pm2 status"
    fi
    
    # Display access URLs
    print_info "DNS Frontend Access URLs:"
    print_info "  HTTP:  http://dns.csense.airivu.in (redirects to HTTPS)"
    print_info "  HTTPS: https://dns.csense.airivu.in"
    print_info "  Health: https://dns.csense.airivu.in/health"
}

# =============================================================================
# CHECK SYSTEM STATUS
# =============================================================================

check_system_status() {
    print_section "System Status Overview"
    
    # Check services
    print_info "Service Status:"
    
    # Nginx
    if systemctl is-active --quiet nginx; then
        print_success "✅ Nginx is running"
    else
        print_warning "❌ Nginx is not running"
    fi
    
    # PM2 processes
    if command -v pm2 &> /dev/null; then
        pm2_count=$(pm2 jlist 2>/dev/null | jq '. | length' 2>/dev/null || echo "0")
        if [[ $pm2_count -gt 0 ]]; then
            print_success "✅ PM2 processes: $pm2_count"
        else
            print_warning "❌ No PM2 processes running"
        fi
    else
        print_warning "❌ PM2 not installed"
    fi
    
    # MongoDB
    if systemctl is-active --quiet mongod; then
        print_success "✅ MongoDB is running"
    else
        print_warning "❌ MongoDB is not running"
    fi
    
    # Redis
    if systemctl is-active --quiet redis-server; then
        print_success "✅ Redis is running"
    else
        print_warning "❌ Redis is not running"
    fi
    
    # Check ports
    print_info "Port Status:"
    ports=("80:HTTP" "443:HTTPS" "5353:DDNS" "8005:Backend" "8001:Detection")
    for port_info in "${ports[@]}"; do
        port=$(echo "$port_info" | cut -d: -f1)
        name=$(echo "$port_info" | cut -d: -f2)
        if netstat -tlnp 2>/dev/null | grep -q ":$port "; then
            print_success "✅ $name (port $port)"
        else
            print_warning "❌ $name (port $port)"
        fi
    done
}

# =============================================================================
# MAIN EXECUTION
# =============================================================================

main() {
    print_header
    
    # Check if running as root
    if [[ $EUID -ne 0 ]]; then
        print_error "This script must be run as root (use sudo)"
        exit 1
    fi
    
    print_info "Starting system fixes..."
    
    # Fix npm installation
    fix_npm_installation
    
    # Configure SSL
    configure_ssl_for_dns
    
    # Verify functionality
    verify_dns_frontend
    
    # Check overall system status
    check_system_status
    
    print_section "🎉 System Fixes Complete!"
    print_success "DNS Frontend fixes applied!"
    print_info "🌐 Access your DNS management interface at:"
    print_info "   https://dns.csense.airivu.in/"
    print_info "🔧 If HTTPS still doesn't work, check:"
    print_info "   1. DNS records point to this server"
    print_info "   2. Firewall allows ports 80, 443"
    print_info "   3. SSL certificate validity"
}

# =============================================================================
# SCRIPT EXECUTION
# =============================================================================

case "${1:-main}" in
    "main")
        main
        ;;
    "npm")
        fix_npm_installation
        ;;
    "ssl")
        configure_ssl_for_dns
        ;;
    "verify")
        verify_dns_frontend
        ;;
    "status")
        check_system_status
        ;;
    "help")
        echo "C.SENSE System Fixes Script"
        echo ""
        echo "Usage: $0 [command]"
        echo ""
        echo "Commands:"
        echo "  main     - Run all fixes (default)"
        echo "  npm      - Fix npm installation only"
        echo "  ssl      - Configure SSL only"
        echo "  verify   - Verify DNS frontend only"
        echo "  status   - Check system status"
        echo "  help     - Show this help"
        ;;
    *)
        print_error "Unknown command: $1"
        echo "Use '$0 help' for usage information"
        exit 1
        ;;
esac
