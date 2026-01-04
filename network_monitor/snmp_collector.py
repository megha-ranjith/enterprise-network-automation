#!/usr/bin/env python3
"""
SNMP-based Network Monitoring System
Phase 2 - Network Visibility
"""

import time
import json
import logging
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/network_monitor.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class DeviceMetric:
    """Device metric data class"""
    device_ip: str
    device_name: str
    metric_type: str  # cpu, memory, latency
    value: float
    threshold: float
    status: str  # ok, warning, critical
    timestamp: str
    unit: str

class SNMPCollector:
    """Network device metric collector (Simulated for learning)"""
    
    THRESHOLDS = {
        'cpu': {'warning': 70, 'critical': 85},
        'memory': {'warning': 65, 'critical': 80},
        'latency': {'warning': 50, 'critical': 100}
    }
    
    def __init__(self, devices_config: List[Dict]):
        """
        Initialize SNMP Collector
        
        Args:
            devices_config: List of device dictionaries with 'name' and 'ip'
        """
        self.devices = devices_config
        self.metrics_db = 'data/network_metrics.db'
        self.collected_metrics = []
        self._init_database()
    
    def _init_database(self):
        """Initialize SQLite database"""
        conn = sqlite3.connect(self.metrics_db)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS device_metrics (
                id INTEGER PRIMARY KEY,
                device_ip TEXT,
                device_name TEXT,
                metric_type TEXT,
                value REAL,
                threshold REAL,
                status TEXT,
                timestamp DATETIME,
                unit TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY,
                device_ip TEXT,
                alert_type TEXT,
                message TEXT,
                severity TEXT,
                timestamp DATETIME,
                resolved BOOLEAN DEFAULT 0
            )
        ''')
        
        conn.commit()
        conn.close()
        logger.info("Database initialized")
    
    def collect_metrics(self, device: Dict) -> List[DeviceMetric]:
        """
        Simulate SNMP metric collection from device
        
        Args:
            device: Device configuration
        
        Returns:
            List of metric objects
        """
        metrics = []
        ip = device['ip']
        name = device['name']
        
        logger.info(f"Collecting metrics from {name} ({ip})")
        
        import random
        
        # Simulate CPU metric
        cpu_value = random.uniform(20, 85)
        cpu_threshold = self.THRESHOLDS['cpu']['critical']
        cpu_status = 'critical' if cpu_value > 85 else 'warning' if cpu_value > 70 else 'ok'
        
        metrics.append(DeviceMetric(
            device_ip=ip,
            device_name=name,
            metric_type='cpu',
            value=cpu_value,
            threshold=cpu_threshold,
            status=cpu_status,
            timestamp=datetime.now().isoformat(),
            unit='%'
        ))
        
        # Simulate Memory metric
        memory_value = random.uniform(30, 80)
        memory_threshold = self.THRESHOLDS['memory']['critical']
        memory_status = 'critical' if memory_value > 80 else 'warning' if memory_value > 65 else 'ok'
        
        metrics.append(DeviceMetric(
            device_ip=ip,
            device_name=name,
            metric_type='memory',
            value=memory_value,
            threshold=memory_threshold,
            status=memory_status,
            timestamp=datetime.now().isoformat(),
            unit='%'
        ))
        
        # Simulate Latency metric
        latency_value = random.uniform(10, 80)
        latency_threshold = self.THRESHOLDS['latency']['critical']
        latency_status = 'critical' if latency_value > 100 else 'warning' if latency_value > 50 else 'ok'
        
        metrics.append(DeviceMetric(
            device_ip=ip,
            device_name=name,
            metric_type='latency',
            value=latency_value,
            threshold=latency_threshold,
            status=latency_status,
            timestamp=datetime.now().isoformat(),
            unit='ms'
        ))
        
        return metrics
    
    def store_metrics(self, metrics: List[DeviceMetric]):
        """Store metrics in database"""
        conn = sqlite3.connect(self.metrics_db)
        cursor = conn.cursor()
        
        for metric in metrics:
            cursor.execute('''
                INSERT INTO device_metrics 
                (device_ip, device_name, metric_type, value, threshold, status, timestamp, unit)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (metric.device_ip, metric.device_name, metric.metric_type, 
                  metric.value, metric.threshold, metric.status, metric.timestamp, metric.unit))
        
        conn.commit()
        conn.close()
    
    def check_thresholds_and_alert(self, metrics: List[DeviceMetric]):
        """Generate alerts if thresholds exceeded"""
        conn = sqlite3.connect(self.metrics_db)
        cursor = conn.cursor()
        
        for metric in metrics:
            if metric.status in ['warning', 'critical']:
                message = f"{metric.device_name}: {metric.metric_type} at {metric.value}{metric.unit}"
                cursor.execute('''
                    INSERT INTO alerts (device_ip, alert_type, message, severity, timestamp)
                    VALUES (?, ?, ?, ?, ?)
                ''', (metric.device_ip, metric.metric_type, message, metric.status, datetime.now().isoformat()))
                
                logger.warning(f"ALERT: {message}")
        
        conn.commit()
        conn.close()
    
    def run_collection_cycle(self):
        """Execute one monitoring cycle"""
        all_metrics = []
        
        for device in self.devices:
            device_metrics = self.collect_metrics(device)
            all_metrics.extend(device_metrics)
            self.check_thresholds_and_alert(device_metrics)
        
        self.store_metrics(all_metrics)
        logger.info(f"Cycle complete: {len(all_metrics)} metrics collected")
        
        return all_metrics
    
    def start_continuous_monitoring(self, interval: int = 60):
        """Start continuous monitoring loop"""
        logger.info(f"Starting monitoring (interval: {interval}s)")
        logger.info("Press Ctrl+C to stop")
        
        try:
            cycle_count = 0
            while True:
                cycle_count += 1
                logger.info(f"\n=== Monitoring Cycle {cycle_count} ===")
                self.run_collection_cycle()
                time.sleep(interval)
        except KeyboardInterrupt:
            logger.info("\nMonitoring stopped by user")

# Example devices
MOCK_DEVICES = [
    {'name': 'Core-Router-1', 'ip': '192.168.1.10'},
    {'name': 'Core-Router-2', 'ip': '192.168.1.11'},
    {'name': 'Firewall-Primary', 'ip': '192.168.0.1'},
]

if __name__ == '__main__':
    collector = SNMPCollector(MOCK_DEVICES)
    # Run for demo: 5 seconds for testing, then stop
    try:
        for i in range(1):  # 1 cycle for quick test
            collector.run_collection_cycle()
            time.sleep(2)
        logger.info("\n✅ SNMP Collector test completed successfully!")
        logger.info("To run continuous monitoring, uncomment the line below:")
        logger.info("# collector.start_continuous_monitoring(interval=60)")
    except Exception as e:
        logger.error(f"Error: {str(e)}")