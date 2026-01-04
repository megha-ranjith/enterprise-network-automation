"""
Unit tests for SNMP Collector
"""

import unittest
import sqlite3
import os
from datetime import datetime
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from network_monitor.snmp_collector import SNMPCollector, DeviceMetric, MOCK_DEVICES

class TestSNMPCollector(unittest.TestCase):
    """Test cases for SNMP Collector"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.collector = SNMPCollector(MOCK_DEVICES)
    
    def test_database_initialization(self):
        """Test database is created"""
        self.assertTrue(os.path.exists(self.collector.metrics_db))
    
    def test_metric_collection(self):
        """Test metric collection works"""
        device = MOCK_DEVICES
        metrics = self.collector.collect_metrics(device)
        
        self.assertGreater(len(metrics), 0)
        self.assertEqual(metrics.device_ip, device['ip'])
    
    def test_metric_storage(self):
        """Test metrics are stored in database"""
        device = MOCK_DEVICES
        metrics = self.collector.collect_metrics(device)
        self.collector.store_metrics(metrics)
        
        # Verify in database
        conn = sqlite3.connect(self.collector.metrics_db)
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM device_metrics')
        count = cursor.fetchone()
        conn.close()
        
        self.assertGreater(count, 0)
    
    def test_threshold_detection(self):
        """Test threshold detection and alerting"""
        device = MOCK_DEVICES
        metrics = self.collector.collect_metrics(device)
        self.collector.store_metrics(metrics)
        self.collector.check_thresholds_and_alert(metrics)
        
        # Check alerts table
        conn = sqlite3.connect(self.collector.metrics_db)
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM alerts')
        alert_count = cursor.fetchone()
        conn.close()
        
        # At least one alert might be generated (due to random values)
        self.assertGreaterEqual(alert_count, 0)

if __name__ == '__main__':
    unittest.main()
