#!/usr/bin/env python3
"""
REST API Server for Network Monitoring
Provides endpoints to retrieve collected metrics
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
import sqlite3
from datetime import datetime, timedelta
import logging

app = Flask(__name__)
CORS(app)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATABASE = 'data/network_metrics.db'

def get_db_connection():
    """Get database connection"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# ============ API ENDPOINTS ============

@app.route('/api/v1/health', methods=['GET'])
def health_check():
    """API health check"""
    return jsonify({
        'status': 'ok',
        'timestamp': datetime.now().isoformat(),
        'service': 'Network Monitoring API'
    })

@app.route('/api/v1/devices', methods=['GET'])
def get_devices():
    """Get list of monitored devices"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT DISTINCT device_ip, device_name FROM device_metrics ORDER BY device_name')
    devices = [dict(row) for row in cursor.fetchall()]
    
    conn.close()
    return jsonify({'devices': devices, 'count': len(devices)})

@app.route('/api/v1/device/<device_ip>/metrics', methods=['GET'])
def get_device_metrics(device_ip):
    """Get latest metrics for a device"""
    hours = request.args.get('hours', 1, type=int)
    metric_type = request.args.get('type', None)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    since = (datetime.now() - timedelta(hours=hours)).isoformat()
    
    if metric_type:
        cursor.execute('''
            SELECT * FROM device_metrics 
            WHERE device_ip = ? AND metric_type = ? AND timestamp > ?
            ORDER BY timestamp DESC
        ''', (device_ip, metric_type, since))
    else:
        cursor.execute('''
            SELECT * FROM device_metrics 
            WHERE device_ip = ? AND timestamp > ?
            ORDER BY timestamp DESC
        ''', (device_ip, since))
    
    metrics = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return jsonify({'metrics': metrics, 'count': len(metrics)})

@app.route('/api/v1/device/<device_ip>/health', methods=['GET'])
def get_device_health(device_ip):
    """Get overall health status of device"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT metric_type, value, status, timestamp
        FROM device_metrics
        WHERE device_ip = ?
        ORDER BY timestamp DESC
        LIMIT 5
    ''', (device_ip,))
    
    metrics = [dict(row) for row in cursor.fetchall()]
    
    statuses = [m['status'] for m in metrics]
    overall_status = 'critical' if 'critical' in statuses else 'warning' if 'warning' in statuses else 'ok'
    
    conn.close()
    
    return jsonify({
        'device_ip': device_ip,
        'status': overall_status,
        'metrics': metrics
    })

@app.route('/api/v1/alerts', methods=['GET'])
def get_alerts():
    """Get active alerts"""
    limit = request.args.get('limit', 50, type=int)
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT * FROM alerts 
        WHERE resolved = 0
        ORDER BY timestamp DESC
        LIMIT ?
    ''', (limit,))
    
    alerts = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return jsonify({'alerts': alerts, 'count': len(alerts)})

@app.route('/api/v1/summary', methods=['GET'])
def get_summary():
    """Get network health summary"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT status, COUNT(*) as count
        FROM device_metrics
        WHERE timestamp > datetime('now', '-1 hour')
        GROUP BY status
    ''')
    
    status_counts = {row: row for row in cursor.fetchall()}
    
    cursor.execute('SELECT COUNT(*) FROM alerts WHERE resolved = 0')
    active_alerts = cursor.fetchone()
    
    conn.close()
    
    return jsonify({
        'timestamp': datetime.now().isoformat(),
        'metrics': status_counts,
        'active_alerts': active_alerts
    })

# ============ ERROR HANDLERS ============

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def server_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    logger.info("Starting Network Monitoring API Server...")
    logger.info("Available at: http://localhost:5000")
    logger.info("API Documentation: http://localhost:5000/api/v1/health")
    app.run(host='0.0.0.0', port=5000, debug=True)
