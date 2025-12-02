"""
Web server for Person Tracking System
Serves video stream via HTTP/WebSocket for remote access
"""
import cv2
import numpy as np
import time
import threading
import os
from collections import deque
from flask import Flask, Response, render_template_string, request, jsonify
from flask_socketio import SocketIO, emit
import base64
import io
from PIL import Image
from pathlib import Path

import config
from detector import PersonDetector
from tracker import PersonTracker
from face_recognition import FaceRecognizer
from database import PersonDatabase
from store_database import StoreDatabase
from visualizer import Visualizer
from shoplifting_detector import ShopliftingDetector
from multi_model_detector import MultiModelShopliftingDetector


# HTML template for web interface
HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>Visenty - Retail Security System</title>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Inter', Arial, sans-serif;
            background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 100%);
            color: #fff;
            padding: 0;
            overflow-x: hidden;
            min-height: 100vh;
        }
        .top-bar {
            background: rgba(15, 15, 26, 0.95);
            backdrop-filter: blur(20px);
            padding: 20px 40px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid rgba(0, 245, 255, 0.2);
            box-shadow: 0 2px 20px rgba(0, 0, 0, 0.3);
        }
        .logo-section {
            display: flex;
            align-items: center;
            gap: 16px;
        }
        .logo-icon {
            width: 44px;
            height: 44px;
            background: linear-gradient(135deg, #00f5ff 0%, #00c8d4 100%);
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 20px;
            font-weight: 700;
            box-shadow: 0 4px 16px rgba(0, 245, 255, 0.4);
            color: #fff;
        }
        .logo-text {
            display: flex;
            flex-direction: column;
        }
        .logo-title {
            font-size: 22px;
            font-weight: 700;
            color: #fff;
            letter-spacing: -0.5px;
        }
        .logo-subtitle {
            font-size: 11px;
            color: #8e8e93;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-top: 2px;
        }
        .top-bar-left {
            display: flex;
            gap: 48px;
            align-items: center;
        }
        .top-bar-right {
            display: flex;
            gap: 10px;
            align-items: center;
        }
        .nav-btn {
            padding: 10px 20px;
            background: rgba(255, 255, 255, 0.06);
            color: rgba(255, 255, 255, 0.8);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 10px;
            cursor: pointer;
            font-size: 13px;
            font-weight: 600;
            transition: all 0.25s ease;
            text-decoration: none;
            display: inline-flex;
            align-items: center;
            gap: 8px;
        }
        .nav-btn:hover {
            background: rgba(255, 255, 255, 0.1);
            border-color: rgba(0, 245, 255, 0.4);
            color: #fff;
            transform: translateY(-1px);
        }
        .nav-btn.active {
            background: rgba(0, 245, 255, 0.15);
            border-color: #00f5ff;
            color: #00f5ff;
        }
        .container {
            max-width: 100%;
            margin: 0 auto;
            padding: 20px;
            height: calc(100vh - 100px);
        }
        .info {
            background: rgba(26, 26, 26, 0.8);
            backdrop-filter: blur(10px);
            padding: 20px 25px;
            border-radius: 12px;
            margin-bottom: 20px;
            display: flex;
            gap: 40px;
            flex-wrap: wrap;
            border: 1px solid rgba(255, 255, 255, 0.05);
        }
        .info-item {
            display: flex;
            flex-direction: column;
            min-width: 80px;
        }
        .info-label {
            font-size: 11px;
            color: #888;
            margin-bottom: 6px;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        .info-value {
            font-size: 20px;
            font-weight: 600;
            color: #00f5ff;
        }
        #video-container {
            text-align: center;
            background: #000;
            border-radius: 16px;
            padding: 20px;
            box-shadow: 0 8px 40px rgba(0, 0, 0, 0.5);
            border: 1px solid rgba(255, 255, 255, 0.08);
        }
        #video-stream {
            max-width: 100%;
            height: auto;
            border-radius: 12px;
            display: block;
            margin: 0 auto;
        }
        .status-indicator {
            display: inline-block;
            width: 10px;
            height: 10px;
            border-radius: 50%;
            margin-right: 8px;
            background: #8e8e93;
        }
        .status-indicator.active {
            background: #34C759;
            box-shadow: 0 0 10px rgba(52, 199, 89, 0.6);
        }
        .btn {
            padding: 12px 24px;
            border: none;
            border-radius: 10px;
            cursor: pointer;
            font-size: 14px;
            font-weight: 600;
            transition: all 0.25s ease;
            display: inline-flex;
            align-items: center;
            gap: 8px;
        }
        .btn-primary {
            background: #00f5ff;
            color: #fff;
        }
        .btn-primary:hover {
            background: #00c8d4;
            transform: translateY(-1px);
            box-shadow: 0 4px 16px rgba(0, 245, 255, 0.4);
        }
        .btn-secondary {
            background: rgba(255, 255, 255, 0.08);
            color: #fff;
            border: 1px solid rgba(255, 255, 255, 0.15);
        }
        .btn-secondary:hover {
            background: rgba(255, 255, 255, 0.12);
        }
        .btn-toggle {
            padding: 10px 20px;
            background: rgba(142, 142, 147, 0.3);
            color: #fff;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-size: 13px;
            font-weight: 600;
            transition: all 0.25s ease;
        }
        .btn-toggle.active {
            background: #00f5ff;
            box-shadow: 0 2px 8px rgba(0, 245, 255, 0.3);
        }
        .btn-toggle:hover {
            opacity: 0.9;
        }
        .link-btn {
            color: #00f5ff;
            text-decoration: none;
            font-weight: 500;
            transition: color 0.25s ease;
        }
        .link-btn:hover {
            color: #00c8d4;
        }
        .modal {
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.85);
            backdrop-filter: blur(5px);
            z-index: 2000;
            justify-content: center;
            align-items: center;
        }
        .modal-content {
            background: rgba(26, 26, 46, 0.98);
            padding: 40px;
            border-radius: 20px;
            max-width: 520px;
            width: 90%;
            max-height: 90vh;
            overflow-y: auto;
            border: 1px solid rgba(0, 245, 255, 0.2);
            box-shadow: 0 12px 48px rgba(0, 0, 0, 0.6);
        }
        .modal-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 30px;
            padding-bottom: 20px;
            border-bottom: 1px solid rgba(255, 255, 255, 0.1);
        }
        .modal-title {
            color: #00f5ff;
            font-size: 26px;
            font-weight: 700;
            letter-spacing: -0.5px;
        }
        .close-btn {
            background: none;
            border: none;
            color: #888;
            font-size: 28px;
            cursor: pointer;
            padding: 0;
            width: 30px;
            height: 30px;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 50%;
            transition: all 0.3s ease;
        }
        .close-btn:hover {
            background: rgba(255, 255, 255, 0.1);
            color: #fff;
        }
        .setting-group {
            margin-bottom: 25px;
        }
        .setting-label {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 12px;
        }
        .setting-label-text {
            color: #fff;
            font-size: 15px;
            font-weight: 500;
        }
        .setting-value {
            color: #00f5ff;
            font-size: 16px;
            font-weight: 600;
            min-width: 50px;
            text-align: right;
        }
        .slider {
            width: 100%;
            height: 6px;
            border-radius: 3px;
            background: rgba(255, 255, 255, 0.1);
            outline: none;
            -webkit-appearance: none;
        }
        .slider::-webkit-slider-thumb {
            -webkit-appearance: none;
            appearance: none;
            width: 20px;
            height: 20px;
            border-radius: 50%;
            background: #00f5ff;
            cursor: pointer;
            box-shadow: 0 2px 8px rgba(0, 245, 255, 0.4);
        }
        .slider::-moz-range-thumb {
            width: 20px;
            height: 20px;
            border-radius: 50%;
            background: #00f5ff;
            cursor: pointer;
            border: none;
            box-shadow: 0 2px 8px rgba(0, 245, 255, 0.4);
        }
        .slider:hover::-webkit-slider-thumb {
            background: #00c8d4;
            box-shadow: 0 3px 12px rgba(0, 245, 255, 0.6);
        }
        .setting-description {
            color: #888;
            font-size: 12px;
            margin-top: 8px;
            line-height: 1.4;
        }
        .modal-actions {
            display: flex;
            gap: 12px;
            margin-top: 30px;
        }
        .modal-actions button {
            flex: 1;
            padding: 12px;
            font-size: 15px;
        }
        .dashboard-grid {
            display: flex;
            gap: 16px;
            margin-bottom: 24px;
            flex-wrap: wrap;
        }
        .dashboard-card {
            background: rgba(26, 26, 46, 0.6);
            backdrop-filter: blur(20px);
            padding: 16px 20px;
            border-radius: 12px;
            border: 1px solid rgba(255, 255, 255, 0.08);
            transition: all 0.3s ease;
            flex: 1;
            min-width: 180px;
        }
        .dashboard-card:hover {
            border-color: rgba(0, 245, 255, 0.3);
            background: rgba(26, 26, 46, 0.8);
        }
        .dashboard-card-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 8px;
        }
        .dashboard-card-title {
            font-size: 11px;
            color: #8e8e93;
            text-transform: uppercase;
            letter-spacing: 0.6px;
            font-weight: 600;
        }
        .dashboard-card-value {
            font-size: 28px;
            font-weight: 700;
            background: linear-gradient(135deg, #00f5ff 0%, #00c8d4 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            letter-spacing: -1px;
        }
        .dashboard-card-icon {
            font-size: 24px;
            opacity: 0.6;
        }
        .recording-indicator {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            padding: 8px 14px;
            background: rgba(255, 59, 48, 0.2);
            border: 1px solid rgba(255, 59, 48, 0.4);
            border-radius: 8px;
            font-size: 12px;
            font-weight: 600;
            color: #FF3B30;
        }
        .recording-dot {
            width: 8px;
            height: 8px;
            background: #FF3B30;
            border-radius: 50%;
            animation: blink 1s infinite;
        }
        @keyframes blink {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.3; }
        }
        .camera-error-overlay {
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0, 0, 0, 0.95);
            display: none;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            border-radius: 8px;
            z-index: 100;
            pointer-events: auto;
        }
        .camera-error-overlay.show {
            display: flex;
        }
        .camera-error-icon {
            font-size: 80px;
            margin-bottom: 20px;
            opacity: 0.5;
            color: #FF3B30;
        }
        .camera-error-text {
            font-size: 24px;
            font-weight: 600;
            color: #FF3B30;
            margin-bottom: 10px;
        }
        .camera-error-details {
            font-size: 14px;
            color: #8e8e93;
            text-align: center;
            max-width: 500px;
            line-height: 1.6;
            margin-top: 10px;
        }
        .camera-retry-btn {
            margin-top: 20px;
            padding: 12px 24px;
            background: #00f5ff;
            color: #fff;
            border: none;
            border-radius: 10px;
            cursor: pointer;
            font-size: 14px;
            font-weight: 600;
            transition: all 0.25s ease;
        }
        .camera-retry-btn:hover {
            background: #00c8d4;
            transform: translateY(-1px);
            box-shadow: 0 4px 16px rgba(0, 245, 255, 0.4);
        }
        .main-content {
            display: flex;
            gap: 20px;
            align-items: stretch;
            height: calc(100vh - 120px);
        }
        .notification-sidebar {
            width: 280px;
            min-width: 280px;
            max-width: 280px;
            background: rgba(26, 26, 46, 0.8);
            backdrop-filter: blur(20px);
            border-radius: 16px;
            border: 1px solid rgba(0, 245, 255, 0.2);
            padding: 0;
            display: flex;
            flex-direction: column;
            height: 100%;
            overflow: hidden;
        }
        .notification-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 20px 16px 12px 16px;
            border-bottom: 1px solid rgba(0, 245, 255, 0.2);
            flex-shrink: 0;
        }
        .notification-title {
            font-size: 18px;
            font-weight: 700;
            color: #fff;
            letter-spacing: -0.3px;
        }
        .notification-count {
            background: #00f5ff;
            color: #fff;
            padding: 4px 12px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: 600;
        }
        .notification-item {
            background: rgba(255, 255, 255, 0.04);
            border-left: 3px solid #00f5ff;
            border-radius: 10px;
            padding: 12px;
            margin-bottom: 10px;
            cursor: pointer;
            transition: all 0.25s ease;
            position: relative;
        }
        .notification-item:hover {
            background: rgba(0, 245, 255, 0.1);
            transform: translateX(4px);
            border-left-color: #00c8d4;
        }
        .notification-item.new-person {
            border-left-color: #34C759;
        }
        .notification-item.new-person:hover {
            background: rgba(52, 199, 89, 0.1);
            border-left-color: #30D158;
        }
        .notification-item.offender-detected {
            border-left-color: #FF9500;
        }
        .notification-item.offender-detected:hover {
            background: rgba(255, 149, 0, 0.1);
            border-left-color: #FFB340;
        }
        .notification-item.shoplifting-detected {
            border-left-color: #FF3B30;
        }
        .notification-item.shoplifting-detected:hover {
            background: rgba(255, 59, 48, 0.1);
            border-left-color: #FF2D55;
        }
        .filter-buttons {
            display: flex;
            gap: 6px;
            flex-wrap: wrap;
            background: rgba(0, 0, 0, 0.2);
            padding: 6px;
            border-radius: 8px;
            margin: 0 12px 12px 12px;
            flex-shrink: 0;
        }
        #notificationsList {
            flex: 1;
            overflow-y: auto;
            overflow-x: hidden;
            padding: 0 16px 16px 16px;
            min-height: 0;
        }
        #notificationsList::-webkit-scrollbar {
            width: 8px;
        }
        #notificationsList::-webkit-scrollbar-track {
            background: rgba(0, 0, 0, 0.2);
            border-radius: 10px;
        }
        #notificationsList::-webkit-scrollbar-thumb {
            background: rgba(0, 245, 255, 0.4);
            border-radius: 10px;
        }
        #notificationsList::-webkit-scrollbar-thumb:hover {
            background: rgba(0, 245, 255, 0.6);
        }
        .filter-btn {
            padding: 6px 10px;
            background: transparent;
            border: none;
            border-radius: 6px;
            color: rgba(255, 255, 255, 0.6);
            font-size: 10px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.2s ease;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        .filter-btn:hover {
            background: rgba(255, 255, 255, 0.08);
            color: rgba(255, 255, 255, 0.9);
        }
        .filter-btn.active {
            background: #00f5ff;
            color: #fff;
            box-shadow: 0 2px 8px rgba(0, 245, 255, 0.3);
        }
        .notification-icon {
            font-size: 18px;
            font-weight: 700;
            margin-right: 12px;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 32px;
            height: 32px;
            border-radius: 8px;
            background: rgba(0, 245, 255, 0.15);
            color: #00f5ff;
            flex-shrink: 0;
        }
        .notification-item.shoplifting-detected .notification-icon {
            background: rgba(255, 59, 48, 0.15);
            color: #FF3B30;
        }
        .notification-item.offender-detected .notification-icon {
            background: rgba(255, 149, 0, 0.15);
            color: #FF9500;
        }
        .notification-item.new-person .notification-icon {
            background: rgba(52, 199, 89, 0.15);
            color: #34C759;
        }
        .notification-content {
            display: flex;
            align-items: flex-start;
        }
        .notification-text {
            flex: 1;
        }
        .notification-title-text {
            font-size: 14px;
            font-weight: 600;
            color: #fff;
            margin-bottom: 4px;
        }
        .notification-details {
            font-size: 12px;
            color: #888;
            line-height: 1.4;
        }
        .notification-time {
            font-size: 11px;
            color: #666;
            margin-top: 8px;
        }
        .notification-badge {
            position: absolute;
            top: 10px;
            right: 10px;
            width: 8px;
            height: 8px;
            background: #00f5ff;
            border-radius: 50%;
            animation: pulse-badge 2s infinite;
        }
        @keyframes pulse-badge {
            0%, 100% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.5; transform: scale(1.2); }
        }
        .video-wrapper {
            flex: 1;
            min-width: 0;
            display: flex;
            flex-direction: column;
            height: 100%;
            max-width: calc(100% - 300px);
        }
        .empty-notifications {
            text-align: center;
            padding: 40px 20px;
            color: #888;
            font-size: 14px;
        }
        #video-stream {
            width: 100% !important;
            height: auto;
            max-height: calc(100vh - 140px);
            object-fit: contain;
        }
        .toast {
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 16px 24px;
            border-radius: 12px;
            color: #fff;
            font-weight: 600;
            font-size: 14px;
            z-index: 3000;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.4);
            animation: slideIn 0.3s ease-out;
            max-width: 400px;
            display: flex;
            align-items: center;
            gap: 12px;
        }
        .toast.success {
            background: linear-gradient(135deg, #34C759 0%, #30D158 100%);
            border-left: 4px solid #30D158;
        }
        .toast.error {
            background: linear-gradient(135deg, #FF3B30 0%, #FF2D55 100%);
            border-left: 4px solid #FF2D55;
        }
        .toast.warning {
            background: linear-gradient(135deg, #FF9500 0%, #FFB340 100%);
            border-left: 4px solid #FFB340;
        }
        @keyframes slideIn {
            from {
                transform: translateX(400px);
                opacity: 0;
            }
            to {
                transform: translateX(0);
                opacity: 1;
            }
        }
        .toast-icon {
            font-size: 20px;
        }
        .video-wrapper {
            background: rgba(0, 0, 0, 0.2);
            border-radius: 16px;
            padding: 16px;
            box-shadow: 0 12px 48px rgba(0, 0, 0, 0.5);
        }
        #video-container {
            border-radius: 12px;
            overflow: hidden;
            box-shadow: 0 8px 40px rgba(0, 0, 0, 0.7);
            width: 100%;
            position: relative;
        }
        #video-stream {
            max-width: 100%;
            max-height: 100%;
            width: 100%;
            height: 100%;
            object-fit: contain;
        }
        
        /* Manual Events Popup Window */
        .manual-events-window {
            display: none;
            position: fixed;
            top: 100px;
            left: 100px;
            background: linear-gradient(135deg, #1a1a2a 0%, #0a0a1a 100%);
            border: 2px solid rgba(255, 68, 68, 0.3);
            border-radius: 12px;
            padding: 0;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.8);
            z-index: 10000;
            width: 350px;
            max-width: 90vw;
            user-select: none;
        }
        .manual-events-window.dragging {
            opacity: 0.9;
            cursor: grabbing !important;
        }
        .manual-events-window.show {
            display: block;
        }
        .manual-events-body {
            padding: 20px;
        }
        .manual-events-overlay {
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.7);
            backdrop-filter: blur(5px);
            z-index: 9999;
        }
        .manual-events-overlay.show {
            display: block;
        }
        .manual-events-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            cursor: grab;
            padding: 15px 20px;
            border-bottom: 1px solid rgba(255, 68, 68, 0.2);
            border-radius: 12px 12px 0 0;
            background: rgba(255, 68, 68, 0.05);
        }
        .manual-events-header:active {
            cursor: grabbing;
        }
        .manual-events-title {
            font-size: 18px;
            font-weight: 700;
            color: #fff;
            text-transform: uppercase;
            letter-spacing: 1px;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .drag-hint {
            font-size: 11px;
            color: #888;
            font-weight: normal;
            text-transform: none;
            letter-spacing: normal;
        }
        .manual-events-close {
            background: rgba(255, 68, 68, 0.2);
            border: 1px solid rgba(255, 68, 68, 0.3);
            color: #ff4444;
            width: 30px;
            height: 30px;
            border-radius: 6px;
            cursor: pointer;
            font-size: 18px;
            display: flex;
            align-items: center;
            justify-content: center;
            transition: all 0.2s;
        }
        .manual-events-close:hover {
            background: rgba(255, 68, 68, 0.3);
            transform: scale(1.1);
        }
        .manual-event-input {
            width: 100%;
            background: rgba(0, 0, 0, 0.4);
            border: 1px solid rgba(255, 255, 255, 0.1);
            color: #fff;
            padding: 10px 12px;
            border-radius: 6px;
            font-size: 13px;
            margin-bottom: 15px;
            box-sizing: border-box;
        }
        .manual-event-input:focus {
            outline: none;
            border-color: rgba(255, 68, 68, 0.5);
        }
        .manual-event-input::placeholder {
            color: #666;
        }
        .manual-event-buttons {
            display: flex;
            flex-direction: column;
            gap: 10px;
        }
        .manual-event-btn {
            background: linear-gradient(135deg, #2a2a3a 0%, #1a1a2a 100%);
            border: 1px solid rgba(255, 255, 255, 0.1);
            color: #fff;
            padding: 12px 15px;
            border-radius: 8px;
            cursor: pointer;
            font-size: 13px;
            font-weight: 600;
            transition: all 0.2s;
            text-align: left;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .manual-event-btn:hover {
            background: linear-gradient(135deg, #3a3a4a 0%, #2a2a3a 100%);
            border-color: rgba(255, 255, 255, 0.2);
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(0, 0, 0, 0.3);
        }
        .manual-event-btn:active {
            transform: translateY(0);
        }
        .manual-event-btn.shoplifting {
            border-left: 4px solid #ff4444;
        }
        .manual-event-btn.offender {
            border-left: 4px solid #ff8800;
        }
        .manual-event-btn.person {
            border-left: 4px solid #00aaff;
        }
        .event-key-hint {
            font-size: 11px;
            background: rgba(255, 255, 255, 0.1);
            padding: 4px 8px;
            border-radius: 4px;
            color: #aaa;
            font-weight: normal;
        }
        .manual-events-hint {
            margin-top: 15px;
            padding: 10px;
            background: rgba(0, 170, 255, 0.1);
            border: 1px solid rgba(0, 170, 255, 0.2);
            border-radius: 6px;
            font-size: 11px;
            color: #88ccff;
            line-height: 1.5;
        }
        .quick-id-display {
            margin-bottom: 10px;
            padding: 8px 12px;
            background: rgba(255, 68, 68, 0.15);
            border: 1px solid rgba(255, 68, 68, 0.3);
            border-radius: 6px;
            text-align: center;
            font-size: 13px;
            color: #ff8888;
            min-height: 32px;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .quick-id-display.active {
            background: rgba(255, 68, 68, 0.25);
            border-color: rgba(255, 68, 68, 0.5);
            color: #ffaaaa;
            font-weight: 600;
        }
    </style>
</head>
<body>
    <div class="top-bar">
        <div class="logo-section">
            <div class="logo-icon">V</div>
            <div class="logo-text">
                <div class="logo-title">Visenty</div>
                <div class="logo-subtitle">Retail Security System</div>
            </div>
        </div>
        <div class="top-bar-left">
            <div class="info-item">
                <span class="info-label">System Status</span>
                <span class="info-value">
                    <span class="status-indicator" id="status-indicator"></span>
                    <span id="status" style="font-size: 13px;">Connecting...</span>
                </span>
            </div>
            <div class="info-item">
                <span class="info-label">FPS</span>
                <span class="info-value" id="fps" style="font-size: 18px;">0.0</span>
            </div>
            <div class="info-item">
                <span class="info-label">Active Tracks</span>
                <span class="info-value" id="tracks" style="font-size: 18px;">0</span>
            </div>
            <div class="info-item">
                <span class="info-label">Camera</span>
                <div style="display: flex; gap: 6px; align-items: center;">
                    <select id="cameraSelect" onchange="switchCamera()" class="btn-toggle" style="padding: 4px 8px; font-size: 11px; min-width: 80px; cursor: pointer;">
                        <option value="0">Camera 0</option>
                        <option value="1" selected>Camera 1</option>
                        <option value="2">Camera 2</option>
                        <option value="3">Camera 3</option>
                    </select>
                    <button onclick="rotateCamera()" class="btn-toggle" style="padding: 4px 8px; font-size: 11px; min-width: 50px;" title="Rotate camera view">
                        <span id="rotationIcon">↻ <span id="rotationDegrees">0°</span></span>
                    </button>
                </div>
            </div>
            </div>
        <div class="top-bar-right">
            <!-- Control Panel -->
            <div style="display: flex; align-items: center; gap: 8px; padding: 6px 12px; background: rgba(255, 255, 255, 0.04); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 8px; margin-right: 12px;">
                <span style="font-size: 11px; color: #8e8e93; font-weight: 500;">Detection</span>
                <button id="shopliftingToggle" onclick="toggleShoplifting()" class="btn-toggle" style="padding: 4px 12px; font-size: 11px; min-width: 45px;">OFF</button>
                <span style="font-size: 12px; color: #00f5ff; font-weight: 600;" id="detectionCount">0</span>
                <div style="width: 1px; height: 20px; background: rgba(255, 255, 255, 0.1); margin: 0 4px;"></div>
                <button id="recordToggle" onclick="toggleRecording()" class="btn-toggle" style="padding: 4px 12px; font-size: 11px; min-width: 45px;">REC</button>
                <div class="recording-indicator" id="recordingStatus" style="display: none; font-size: 11px; padding: 0;">
                    <div class="recording-dot"></div>
                </div>
                <div style="width: 1px; height: 20px; background: rgba(255, 255, 255, 0.1); margin: 0 4px;"></div>
                <button onclick="toggleQuickSettings()" style="background: none; border: none; color: #8e8e93; font-size: 16px; cursor: pointer; padding: 2px 6px; transition: color 0.2s ease;">⚙</button>
                <button class="btn-toggle" onclick="toggleManualEventsWindow()" style="padding: 4px 12px; font-size: 11px;">Events</button>
            </div>
            
            <!-- Navigation -->
            <div style="display: flex; gap: 8px;">
                <a href="/offenders" class="nav-btn">Offenders</a>
                <a href="/evidence" class="nav-btn">Evidence</a>
                <a href="/persons" class="nav-btn">Persons</a>
                <a href="/store" class="nav-btn">🏪 Store</a>
                <button class="nav-btn" onclick="openSettings()">Settings</button>
            </div>
                </div>
                </div>
    
    <div class="container">
        <!-- Confidence Slider Modal (appears when clicking settings icon) -->
        <div id="quickSettingsPanel" style="display: none; position: fixed; top: 80px; right: 20px; background: rgba(26, 26, 46, 0.95); backdrop-filter: blur(20px); padding: 20px; border-radius: 12px; border: 1px solid rgba(0, 245, 255, 0.2); box-shadow: 0 8px 32px rgba(0, 0, 0, 0.5); z-index: 2000; min-width: 300px;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;">
                <span style="font-size: 14px; color: #fff; font-weight: 600;">Shoplifting Settings</span>
                <button onclick="closeQuickSettings()" style="background: none; border: none; color: #8e8e93; font-size: 20px; cursor: pointer; padding: 0; width: 24px; height: 24px;">×</button>
            </div>
            
            <!-- Detection Model Selector -->
            <div style="margin-bottom: 16px;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                    <span style="font-size: 12px; color: #8e8e93; text-transform: uppercase; letter-spacing: 0.5px;">Detection Model</span>
                </div>
                <select id="detectionModelSelect" onchange="switchDetectionModel(this.value)" 
                    style="width: 100%; padding: 10px; background: rgba(255, 255, 255, 0.05); border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 8px; color: #fff; font-size: 13px; cursor: pointer; transition: all 0.2s ease;">
                    <option value="VLM API Detection (GLM-V)">🌐 VLM API (GLM-V)</option>
                    <option value="YOLOv8 Shoplifting Detection">🔍 YOLOv8 Local</option>
                    <option value="SlowFast 3D CNN">⚡ SlowFast 3D CNN</option>
                    <option value="Pose-Based Detection">🧍 Pose-Based</option>
                    <option value="Motion-Based Detection">🏃 Motion-Based</option>
                </select>
                <div style="font-size: 11px; color: #666; margin-top: 6px; line-height: 1.4;">
                    <span id="modelDescription">VLM API uses cloud-based AI for accurate detection</span>
                </div>
            </div>
            
            <!-- Confidence Threshold -->
            <div style="margin-bottom: 12px;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                    <span style="font-size: 12px; color: #8e8e93; text-transform: uppercase; letter-spacing: 0.5px;">Confidence Threshold</span>
                    <span style="font-size: 13px; color: #00f5ff; font-weight: 600;" id="quickConfidenceValue">0.50</span>
                </div>
                <input type="range" id="quickConfidenceSlider" class="slider" min="0.1" max="1.0" step="0.01" value="0.50" 
                    oninput="updateQuickConfidence(this.value)" style="width: 100%; height: 4px;">
                <div style="font-size: 11px; color: #666; margin-top: 8px; line-height: 1.4;">
                    Lower = more sensitive (more detections)<br>
                    Higher = less sensitive (fewer false positives)
                </div>
            </div>
        </div>
        
        <!-- Toast Notification Container -->
        <div id="toastContainer" style="position: fixed; top: 20px; right: 20px; z-index: 3000; pointer-events: none;"></div>
        
        <!-- Shoplifting Alert Banner -->
        <div id="shopliftingAlert" style="display: none; position: fixed; top: 24px; right: 24px; background: linear-gradient(135deg, #FF3B30 0%, #FF2D55 100%); color: #fff; padding: 20px 28px; border-radius: 12px; z-index: 2500; box-shadow: 0 8px 32px rgba(255,59,48,0.5); animation: pulse 1s infinite; border: 1px solid rgba(255,255,255,0.2); backdrop-filter: blur(20px);">
            <h2 style="margin: 0 0 10px 0; font-size: 18px; font-weight: 700; letter-spacing: -0.3px;">
                SHOPLIFTING DETECTED
            </h2>
            <p id="alertDetails" style="margin: 0 0 14px 0; font-size: 13px; opacity: 0.95; font-weight: 500;"></p>
            <button onclick="closeAlert()" style="padding: 8px 18px; background: rgba(255,255,255,0.2); color: #fff; border: 1px solid rgba(255,255,255,0.3); border-radius: 8px; cursor: pointer; font-size: 13px; font-weight: 600; transition: all 0.25s ease;">Dismiss</button>
        </div>
        
        <style>
            @keyframes pulse {
                0%, 100% { transform: scale(1); }
                50% { transform: scale(1.02); }
            }
        </style>
        
        <div class="main-content">
            <!-- Notification Sidebar -->
            <div class="notification-sidebar">
                <div class="notification-header">
                    <div class="notification-title">Events</div>
                    <div class="notification-count" id="notificationCount">0</div>
                </div>
                <div class="filter-buttons">
                    <button class="filter-btn active" onclick="filterEvents('all')" id="filterAll">All</button>
                    <button class="filter-btn" onclick="filterEvents('shoplifting')" id="filterShoplifting">Shoplifting</button>
                    <button class="filter-btn" onclick="filterEvents('new_person')" id="filterNewPerson">New Person</button>
                    <button class="filter-btn" onclick="filterEvents('offender')" id="filterOffender">Offender</button>
                </div>
                
                <div id="notificationsList">
                    <div class="empty-notifications">No events yet</div>
                </div>
            </div>
            
            <!-- Video Feed -->
            <div class="video-wrapper">
                <div id="video-container" style="position: relative; background: #000; min-height: 500px;">
            <img id="video-stream" src="/video_feed" alt="Video Stream" 
                         style="cursor: crosshair; user-select: none; border-radius: 8px; display: block; background: #000; width: 100%; height: auto;"
                         onerror="handleVideoError()"
                         onload="handleVideoLoad()"
                 onclick="handleVideoClick(event)"
                 draggable="false">
                    <div id="cameraErrorOverlay" class="camera-error-overlay" style="display: none;">
                        <div class="camera-error-icon">●</div>
                        <div class="camera-error-text">Camera Not Available</div>
                        <div class="camera-error-details">
                            Unable to access camera. Please check:<br>
                            • Camera permissions in System Settings<br>
                            • Camera is not being used by another application<br>
                            • Camera is properly connected
                        </div>
                        <button class="camera-retry-btn" onclick="retryCamera()">Retry Connection</button>
                    </div>
                    <div style="position: absolute; top: 15px; left: 15px; background: rgba(0,0,0,0.85); backdrop-filter: blur(5px); color: #fff; padding: 8px 14px; border-radius: 8px; font-size: 11px; border: 1px solid rgba(255,255,255,0.1); z-index: 5;">
                        Click on a person's bounding box to manage offender record
                    </div>
                    
                    <!-- VLM Concealment Detection Panel -->
                    <div id="vlmAnalysisPanel" style="position: absolute; bottom: 15px; right: 15px; background: rgba(0,0,0,0.94); backdrop-filter: blur(15px); color: #fff; padding: 18px; border-radius: 14px; font-size: 12px; border: 2px solid rgba(0, 245, 255, 0.4); z-index: 10; min-width: 350px; max-width: 450px; display: none; box-shadow: 0 8px 32px rgba(0,0,0,0.6);">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px;">
                            <div style="display: flex; align-items: center; gap: 10px;">
                                <span style="font-size: 15px; font-weight: 700;">📦 Concealment Detection</span>
                                <div id="vlmConnectionIndicator" style="width: 10px; height: 10px; border-radius: 50%; background: #666; box-shadow: 0 0 8px currentColor;"></div>
                            </div>
                            <button onclick="toggleVlmPanel()" style="background: none; border: none; color: #8e8e93; font-size: 20px; cursor: pointer; padding: 0; width: 24px; height: 24px; line-height: 20px;">×</button>
                        </div>
                        
                        <!-- Detection Pipeline Visual -->
                        <div style="margin-bottom: 14px; padding: 12px; background: rgba(255,255,255,0.03); border-radius: 8px; border: 1px solid rgba(255,255,255,0.08);">
                            <div style="font-size: 10px; color: #8e8e93; margin-bottom: 8px; font-weight: 600;">DETECTION PIPELINE</div>
                            <div style="display: flex; align-items: center; gap: 8px; font-size: 11px;">
                                <div id="pipelineMonitor" style="padding: 4px 8px; border-radius: 4px; background: #666;">👁️ Monitor</div>
                                <div style="color: #666;">→</div>
                                <div id="pipelineMotion" style="padding: 4px 8px; border-radius: 4px; background: #666;">🤚 Motion</div>
                                <div style="color: #666;">→</div>
                                <div id="pipelineRisk" style="padding: 4px 8px; border-radius: 4px; background: #666;">📹 Clips</div>
                                <div style="color: #666;">→</div>
                                <div id="pipelineVLM" style="padding: 4px 8px; border-radius: 4px; background: #666;">🧠 VLM</div>
                            </div>
                        </div>
                        
                        <div style="margin-bottom: 10px; padding-bottom: 10px; border-bottom: 1px solid rgba(255,255,255,0.1);">
                            <div style="font-size: 10px; color: #8e8e93; margin-bottom: 6px;">CONTINUOUS MONITORING</div>
                            <div id="vlmPersonInfo" style="font-size: 13px; color: #fff; margin-bottom: 4px;">Person: -</div>
                            <div style="display: flex; justify-content: space-between; align-items: center;">
                                <div style="font-size: 11px; color: #8e8e93;">Active Clips:</div>
                                <div id="vlmActiveClips" style="font-size: 13px; font-weight: 600; color: #00f5ff;">0</div>
                            </div>
                            <div style="margin-top: 4px; font-size: 10px; color: #8e8e93;">
                                <div id="vlmCoverageInfo">Overlapping coverage active</div>
                            </div>
                        </div>
                        
                        <div style="margin-bottom: 10px; padding-bottom: 10px; border-bottom: 1px solid rgba(255,255,255,0.1);">
                            <div style="font-size: 10px; color: #8e8e93; margin-bottom: 6px;">CONCEALMENT STATUS</div>
                            <div id="vlmDetection" style="font-size: 14px; font-weight: 700; margin-bottom: 6px;">⚪ Monitoring...</div>
                            <div style="display: flex; gap: 10px; align-items: center;">
                                <div style="flex: 1;">
                                    <div style="font-size: 10px; color: #8e8e93; margin-bottom: 2px;">Confidence</div>
                                    <div id="vlmConfidence" style="font-size: 13px; color: #fff; font-weight: 600;">0%</div>
                                </div>
                                <div style="flex: 1;">
                                    <div style="font-size: 10px; color: #8e8e93; margin-bottom: 2px;">API Calls Saved</div>
                                    <div id="vlmTokensSaved" style="font-size: 13px; color: #34C759; font-weight: 600;">-</div>
                                </div>
                            </div>
                        </div>
                        
                        <div>
                            <div style="font-size: 10px; color: #8e8e93; margin-bottom: 6px;">🧠 WHAT AI SEES</div>
                            <div id="vlmReason" style="font-size: 12px; color: #e0e0e0; line-height: 1.5; font-style: italic; max-height: 120px; overflow-y: auto;">Waiting for analysis...</div>
                        </div>
                        
                        <div style="margin-top: 12px; padding-top: 12px; border-top: 1px solid rgba(255,255,255,0.1); font-size: 10px; color: #666; text-align: center;" id="vlmLastUpdate">
                            Last update: Never
                        </div>
                    </div>
                    
                    <!-- Staff Alert Banner -->
                    <div id="staffAlertBanner" style="position: absolute; top: 20px; left: 50%; transform: translateX(-50%); background: rgba(255, 59, 48, 0.95); backdrop-filter: blur(10px); color: #fff; padding: 16px 24px; border-radius: 12px; font-size: 14px; font-weight: 600; border: 2px solid #FF3B30; z-index: 100; display: none; min-width: 400px; box-shadow: 0 8px 32px rgba(255, 59, 48, 0.4);">
                        <div style="display: flex; align-items: center; gap: 12px;">
                            <div style="font-size: 24px;">🚨</div>
                            <div style="flex: 1;">
                                <div style="font-size: 16px; font-weight: 700; margin-bottom: 4px;">STAFF ALERT - Possible Concealment</div>
                                <div id="alertDescription" style="font-size: 12px; font-weight: 400; opacity: 0.9;">Item placed into bag/pocket/coat</div>
                            </div>
                            <button onclick="dismissAlert()" style="background: rgba(255,255,255,0.2); border: none; color: #fff; font-size: 12px; padding: 6px 12px; border-radius: 6px; cursor: pointer; font-weight: 600;">Dismiss</button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- Settings Modal -->
        <div id="settingsModal" class="modal">
            <div class="modal-content">
                <div class="modal-header">
                    <h2 class="modal-title">Settings</h2>
                    <button class="close-btn" onclick="closeSettings()">&times;</button>
                </div>
                
                <!-- Video Input Section -->
                <div class="setting-group">
                    <div class="setting-label">
                        <span class="setting-label-text">Video Input Source</span>
                    </div>
                    <div style="margin-bottom: 15px;">
                        <label style="display: flex; align-items: center; gap: 10px; margin-bottom: 10px; cursor: pointer; padding: 8px; border-radius: 6px;">
                            <input type="radio" name="inputSource" value="camera" id="inputCamera" checked style="cursor: pointer;">
                            <span>Webcam</span>
                        </label>
                        <label style="display: flex; align-items: center; gap: 10px; cursor: pointer; padding: 8px; border-radius: 6px;">
                            <input type="radio" name="inputSource" value="video" id="inputVideo" style="cursor: pointer;">
                            <span>Video File</span>
                        </label>
                    </div>
                    <div id="videoUploadSection" style="display: none; margin-top: 10px; padding: 15px; background: rgba(255,255,255,0.03); border-radius: 8px; border: 1px solid rgba(255,255,255,0.1);">
                        <div style="font-size: 11px; color: #888; margin-bottom: 8px;">
                            ✅ Supported: MP4, AVI, MOV, MKV, WMV, FLV, WEBM, MPG, MPEG, 3GP, MTS, M2TS<br>
                            💡 Best: MP4 (H.264) for maximum compatibility
                        </div>
                        <input type="file" id="videoFileInput" accept="video/*,.mp4,.avi,.mov,.mkv,.wmv,.flv,.webm,.m4v,.mpg,.mpeg,.3gp,.mts,.m2ts" style="width: 100%; padding: 10px; background: #2a2a2a; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; color: #fff; font-size: 14px; cursor: pointer; margin-bottom: 10px;">
                        <div id="videoFileInfo" style="margin-top: 8px; font-size: 12px; color: #888; margin-bottom: 10px;"></div>
                        <button onclick="uploadVideoFile()" class="btn btn-primary" style="width: 100%; padding: 10px; margin-bottom: 8px;">Upload & Switch to Video</button>
                        <button onclick="switchToCamera()" class="btn btn-secondary" style="width: 100%; padding: 10px;">Switch Back to Webcam</button>
                    </div>
                    <div class="setting-description">
                        Choose between live webcam feed or upload a CCTV/video file for testing shoplifting detection. Video will loop automatically.
                    </div>
                </div>
                
                <div class="setting-group">
                    <div class="setting-label">
                        <span class="setting-label-text">Detection Model</span>
                    </div>
                    <select id="modelSelector" style="width: 100%; padding: 12px; background: #2a2a2a; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; color: #fff; font-size: 15px; margin-bottom: 10px; outline: none; cursor: pointer;">
                        <option value="">Loading models...</option>
                    </select>
                    <div class="setting-description" id="modelDescription" style="margin-top: 8px;">
                        Select a detection model. Each model uses different techniques.
                    </div>
                </div>
                <div class="setting-group">
                    <div class="setting-label">
                        <span class="setting-label-text">Confidence Threshold</span>
                        <span class="setting-value" id="confidenceValue">0.50</span>
                    </div>
                    <input type="range" id="confidenceSlider" class="slider" min="0.1" max="1.0" step="0.01" value="0.50" 
                           oninput="updateConfidenceValue(this.value)">
                    <div class="setting-description">
                        Lower values = more sensitive (more detections, higher false positives)<br>
                        Higher values = less sensitive (fewer detections, lower false positives)
                    </div>
                </div>
                <div class="setting-group">
                    <div class="setting-label">
                        <span class="setting-label-text">Detection Interval</span>
                        <span class="setting-value" id="intervalValue">1</span>
                    </div>
                    <input type="range" id="intervalSlider" class="slider" min="1" max="30" step="1" value="1" 
                           oninput="updateIntervalValue(this.value)">
                    <div class="setting-description">
                        Process every N frames. Lower = more frequent checks (better accuracy, higher CPU usage)<br>
                        Higher = less frequent checks (lower CPU usage, may miss brief events)
                    </div>
                </div>
                <div class="setting-group">
                    <div class="setting-label">
                        <span class="setting-label-text">Show New Person Events</span>
                        <label style="cursor: pointer; display: flex; align-items: center; gap: 8px;">
                            <input type="checkbox" id="showNewPersonEvents" style="cursor: pointer; width: 18px; height: 18px;">
                            <span style="font-size: 13px; color: #00f5ff; font-weight: 600;" id="showNewPersonEventsLabel">Enabled</span>
                        </label>
                    </div>
                    <div class="setting-description">
                        When enabled, "New Person Detected" events will appear in the Events sidebar. When disabled, new person detections will be silent.
                    </div>
                </div>
                <div class="setting-group" style="border-top: 1px solid rgba(255, 59, 48, 0.3); padding-top: 24px; margin-top: 24px;">
                    <div class="setting-label">
                        <span class="setting-label-text" style="color: #FF3B30;">System Reset</span>
                    </div>
                    <div class="setting-description" style="color: #FF2D55; margin-bottom: 16px;">
                        This will permanently delete ALL data: people database, evidence files, recordings, notifications, and alerts.
                        This action cannot be undone!
                    </div>
                    <button class="btn" onclick="resetSystem()" style="background: #FF3B30; color: #fff; width: 100%; padding: 14px; font-weight: 600;">
                        Reset System (Delete All Data)
                    </button>
                </div>
                <div class="modal-actions">
                    <button class="btn btn-primary" onclick="saveSettings()">Save Settings</button>
                    <button class="btn btn-secondary" onclick="closeSettings()">Cancel</button>
                </div>
            </div>
        </div>
        
        <!-- Manual Events Popup Window -->
        <div class="manual-events-overlay" id="manualEventsOverlay" onclick="closeManualEventsWindow()"></div>
        <div class="manual-events-window" id="manualEventsWindow">
            <div class="manual-events-header" id="manualEventsHeader">
                <div class="manual-events-title">
                    Manual Events
                    <span class="drag-hint">(drag to move)</span>
                </div>
                <button class="manual-events-close" onclick="closeManualEventsWindow()">&times;</button>
            </div>
            
            <div class="manual-events-body">
                <input type="text" id="manualEventPersonId" class="manual-event-input" placeholder="Person ID (optional - leave blank for random person)">
                
                <div class="manual-event-buttons">
                    <button class="manual-event-btn shoplifting" onclick="triggerManualEvent('shoplifting')">
                        <span>Shoplifting Detected</span>
                        <span class="event-key-hint">Press S</span>
                    </button>
                    <button class="manual-event-btn offender" onclick="triggerManualEvent('offender')">
                        <span>Offender Entered</span>
                        <span class="event-key-hint">Press O</span>
                    </button>
                    <button class="manual-event-btn person" onclick="triggerManualEvent('new_person')">
                        <span>New Person</span>
                        <span class="event-key-hint">Press N</span>
                    </button>
                </div>
                
                <div class="manual-events-hint">
                    💡 <strong>Tip:</strong> Type a number then press S/O/N to use that person ID. Leave blank for random person.
                </div>
            </div>
        </div>
        
        <!-- Name Edit Modal -->
        <div id="nameModal" class="modal" style="z-index: 1500;">
            <div class="modal-content" style="max-width: 450px;">
                <div class="modal-header">
                    <h2 class="modal-title">Edit Person Name</h2>
                    <button class="close-btn" onclick="closeNameModal()">&times;</button>
                </div>
                <p style="color: #888; margin-bottom: 20px; font-size: 14px;">Person ID: <span id="modalPersonId" style="color: #fff; font-weight: 600;"></span></p>
                <input type="text" id="personNameInput" placeholder="Enter name (or leave empty for ID)" 
                       style="width: 100%; padding: 12px; background: #2a2a2a; border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; color: #fff; font-size: 15px; margin-bottom: 25px; outline: none;">
                <div class="modal-actions">
                    <button class="btn btn-primary" onclick="savePersonName()">Save</button>
                    <button class="btn btn-secondary" onclick="closeNameModal()">Cancel</button>
                </div>
            </div>
        </div>
    </div>
    
    <script>
        let statsInterval;
        let errorCount = 0;
        
        // Update stats every second
        function updateStats() {
            fetch('/stats', { 
                method: 'GET',
                cache: 'no-cache',
                headers: {
                    'Cache-Control': 'no-cache'
                }
            })
                .then(r => {
                    if (!r.ok) {
                        throw new Error(`HTTP ${r.status}`);
                    }
                    return r.json();
                })
                .then(data => {
                    const fpsEl = document.getElementById('fps');
                    const tracksEl = document.getElementById('tracks');
                    const statusEl = document.getElementById('status');
                    const statusIndicator = document.getElementById('status-indicator');
                    
                    if (fpsEl) fpsEl.textContent = data.fps.toFixed(1);
                    if (tracksEl) tracksEl.textContent = data.tracks || 0;
                    // Note: 'frame' element doesn't exist in HTML, removed
                    if (statusEl) statusEl.textContent = 'Connected';
                    if (statusIndicator) {
                        statusIndicator.classList.add('active');
                        statusIndicator.style.background = '#4CAF50';
                    }
                    errorCount = 0;
                })
                .catch(err => {
                    errorCount++;
                    console.error('Stats fetch error:', err);
                    // Only show error after 5 consecutive failures (more lenient)
                    if (errorCount > 5) {
                        document.getElementById('status').textContent = 'Connection Error';
                        document.getElementById('status-indicator').classList.remove('active');
                        document.getElementById('status-indicator').style.background = '#ff4444';
                    } else {
                        // Still show connected but with warning after 2 errors
                        if (errorCount > 2) {
                            document.getElementById('status').textContent = 'Connecting...';
                            document.getElementById('status-indicator').style.background = '#ffaa00';
                        }
                    }
                });
        }
        
        // Handle image load errors
        document.getElementById('video-stream').addEventListener('error', function() {
            errorCount++;
            // Reload image with cache bust
            this.src = '/video_feed?t=' + Date.now();
        });
        
        // Start updating stats
        statsInterval = setInterval(updateStats, 1000);
        updateStats(); // Initial update
        
        // Refresh video stream more frequently for better display
        setInterval(() => {
            const img = document.getElementById('video-stream');
            if (img && img.complete) {
                // Force refresh every 100ms for smooth video
            img.src = '/video_feed?t=' + Date.now();
            }
        }, 100); // Every 100ms for smooth video
        
        // Also refresh on page visibility change
        document.addEventListener('visibilitychange', function() {
            if (!document.hidden) {
                const img = document.getElementById('video-stream');
                if (img) {
                    img.src = '/video_feed?t=' + Date.now();
                }
            }
        });
        
        // Track bounding boxes for click detection
        let currentTracks = [];
        
        function updateTracks() {
            fetch('/get_tracks')
                .then(r => r.json())
                .then(data => {
                    currentTracks = data.tracks || [];
                    console.log('Updated tracks:', currentTracks.length, 'tracks');
                })
                .catch(err => console.error('Error fetching tracks:', err));
        }
        
        // Update tracks more frequently for better click detection
        setInterval(updateTracks, 500); // Every 500ms
        updateTracks();
        
        // Handle click on video
        function handleVideoClick(event) {
            console.log('Video clicked!');
            const img = document.getElementById('video-stream');
            const rect = img.getBoundingClientRect();
            
            // Check if image is loaded
            if (img.naturalWidth === 0 || img.naturalHeight === 0) {
                console.log('Image not loaded yet');
                return;
            }
            
            const scaleX = img.naturalWidth / rect.width;
            const scaleY = img.naturalHeight / rect.height;
            
            const clickX = (event.clientX - rect.left) * scaleX;
            const clickY = (event.clientY - rect.top) * scaleY;
            
            console.log('Click coordinates:', clickX, clickY);
            console.log('Current tracks:', currentTracks.length);
            
            // Find which track was clicked
            for (const track of currentTracks) {
                if (!track.bbox) continue;
                const [x1, y1, x2, y2] = track.bbox;
                
                console.log('Checking track:', track.track_id, 'bbox:', [x1, y1, x2, y2]);
                
                if (clickX >= x1 && clickX <= x2 && clickY >= y1 && clickY <= y2) {
                    // Found the clicked track - allow clicking on ANY track
                    console.log('Track clicked!', track);
                    const personId = track.person_id;
                    const trackId = track.track_id;
                    
                    // If person has an ID, use it; otherwise use track_id temporarily
                    if (personId && !String(personId).startsWith('Track-')) {
                        openNameModal(personId, track.name || null);
                    } else {
                        // Track doesn't have person ID yet - show message or allow setting name for track
                        alert('Person not yet identified. Please wait until face recognition assigns an ID (ID: X will appear).');
                    }
                    break;
                }
            }
        }
        
        let currentEditingPersonId = null;
        
        function openNameModal(personId, currentName) {
            currentEditingPersonId = personId;
            document.getElementById('modalPersonId').textContent = personId;
            document.getElementById('personNameInput').value = currentName || '';
            document.getElementById('nameModal').style.display = 'flex';
            document.getElementById('personNameInput').focus();
        }
        
        function closeNameModal() {
            document.getElementById('nameModal').style.display = 'none';
            currentEditingPersonId = null;
        }
        
        function savePersonName() {
            const name = document.getElementById('personNameInput').value.trim();
            
            fetch('/update_name', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    person_id: currentEditingPersonId,
                    name: name
                })
            })
            .then(r => r.json())
            .then(data => {
                if (data.success) {
                    console.log('Name updated:', data);
                    closeNameModal();
                    // Refresh page to show updated name
                    setTimeout(() => location.reload(), 500);
                } else {
                    alert('Failed to update name');
                }
            })
            .catch(err => {
                console.error('Error updating name:', err);
                alert('Error updating name');
            });
        }
        
        // Close modal on Escape key
        document.addEventListener('keydown', function(e) {
            if (e.key === 'Escape') {
                closeNameModal();
            }
        });
        
        // Close modal when clicking outside
        document.getElementById('nameModal').addEventListener('click', function(e) {
            if (e.target === this) {
                closeNameModal();
            }
        });
        
        // Camera error handling
        let videoErrorCount = 0;
        let lastVideoLoadTime = Date.now();
        
        function handleVideoError() {
            videoErrorCount++;
            const overlay = document.getElementById('cameraErrorOverlay');
            const img = document.getElementById('video-stream');
            
            // Only show error if we haven't loaded a frame recently
            const timeSinceLastLoad = Date.now() - lastVideoLoadTime;
            if (videoErrorCount > 10 && timeSinceLastLoad > 10000) {
                overlay.classList.add('show');
                img.style.opacity = '0.2';
            } else {
                // Retry loading
                setTimeout(() => {
                    img.src = '/video_feed?t=' + Date.now();
                }, 200);
            }
        }
        
        function handleVideoLoad() {
            videoErrorCount = 0;
            lastVideoLoadTime = Date.now();
            const overlay = document.getElementById('cameraErrorOverlay');
            const img = document.getElementById('video-stream');
            overlay.classList.remove('show');
            img.style.display = 'block';
            img.style.opacity = '1';
            img.style.visibility = 'visible';
            console.log('Video frame loaded, size:', img.naturalWidth, 'x', img.naturalHeight);
        }
        
        // Ensure video is visible on page load
        window.addEventListener('load', function() {
            const img = document.getElementById('video-stream');
            if (img) {
                img.style.display = 'block';
                img.style.visibility = 'visible';
                img.style.opacity = '1';
            }
            
            // Initialize manual events window drag functionality
            initManualEventsDrag();
        });
        
        function retryCamera() {
            videoErrorCount = 0;
            const img = document.getElementById('video-stream');
            img.src = '/video_feed?t=' + Date.now();
        }
        
        // Recording functionality
        let isRecording = false;
        
        function toggleRecording() {
            const newState = !isRecording;
            
            fetch('/toggle_recording', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({enabled: newState})
            })
            .then(r => r.json())
            .then(data => {
                if (data.success) {
                    isRecording = data.recording;
                    updateRecordingUI();
                }
            })
            .catch(err => {
                console.error('Error toggling recording:', err);
            });
        }
        
        function updateRecordingUI() {
            const status = document.getElementById('recordingStatus');
            const btn = document.getElementById('recordToggle');
            
            if (isRecording) {
                status.style.display = 'flex';
                btn.textContent = '⬛';
                btn.style.background = 'rgba(255, 59, 48, 0.8)';
                btn.style.color = '#fff';
                btn.style.borderColor = '#FF3B30';
            } else {
                status.style.display = 'none';
                btn.textContent = 'REC';
                btn.style.background = 'rgba(255, 255, 255, 0.06)';
                btn.style.color = 'rgba(255, 255, 255, 0.6)';
                btn.style.borderColor = 'rgba(255, 255, 255, 0.1)';
            }
        }
        
        // Shoplifting Detection Toggle
        let shopliftingEnabled = false;
        
        function updateShopliftingStatus() {
            fetch('/get_shoplifting_status')
                .then(r => r.json())
                .then(data => {
                    shopliftingEnabled = data.enabled;
                    const btn = document.getElementById('shopliftingToggle');
                    
                    if (data.enabled) {
                        btn.textContent = 'ON';
                        btn.classList.add('active');
                        if (!data.model_loaded) {
                            showToast('Shoplifting model not loaded!', 'warning');
                        }
                    } else {
                        btn.textContent = 'OFF';
                        btn.classList.remove('active');
                    }
                })
                .catch(err => console.error('Error fetching shoplifting status:', err));
        }
        
        // Camera control functions
        let currentOrientation = 0;
        
        function rotateCamera() {
            // Cycle through orientations: 0 -> 90 -> 180 -> 270 -> 0
            currentOrientation = (currentOrientation + 90) % 360;
            
            fetch('/api/camera/rotate', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({orientation: currentOrientation})
            })
            .then(r => r.json())
            .then(data => {
                if (data.success) {
                    document.getElementById('rotationDegrees').textContent = currentOrientation + '°';
                    console.log(`✓ Camera rotated to ${currentOrientation}°`);
                }
            })
            .catch(err => {
                console.error('Error rotating camera:', err);
            });
        }
        
        function switchCamera() {
            const cameraIndex = parseInt(document.getElementById('cameraSelect').value);
            
            fetch('/api/camera/switch', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({camera_index: cameraIndex})
            })
            .then(r => r.json())
            .then(data => {
                if (data.success) {
                    console.log(`✓ Switched to camera ${cameraIndex}`);
                    // Reset orientation when switching cameras
                    currentOrientation = data.orientation || 0;
                    document.getElementById('rotationDegrees').textContent = currentOrientation + '°';
                } else {
                    alert('Failed to switch camera: ' + (data.error || 'Unknown error'));
                }
            })
            .catch(err => {
                console.error('Error switching camera:', err);
                alert('Error switching camera');
            });
        }
        
        function toggleShoplifting() {
            const newState = !shopliftingEnabled;
            
            // Log to browser console for visibility
            console.log('='.repeat(80));
            console.log(`🔄 TOGGLING SHOPLIFTING DETECTION: ${newState ? 'ON' : 'OFF'}`);
            console.log('='.repeat(80));
            
            fetch('/toggle_shoplifting', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({enabled: newState})
            })
            .then(r => r.json())
            .then(data => {
                if (data.success) {
                    shopliftingEnabled = data.enabled;
                    updateShopliftingStatus();
                    
                    // Log the result
                    console.log('='.repeat(80));
                    if (data.enabled) {
                        console.log('✅ SHOPLIFTING DETECTION: ENABLED');
                        console.log(`📡 Model: ${data.current_model || 'VLM API (GLM-V)'}`);
                        console.log('🔍 Check server terminal for API analysis results!');
                        console.log('💡 Look for messages like "🎬 [VLM] Analyzing frame..."');
                        console.log('📺 VLM Analysis panel will appear on video when active!');
                        // Show VLM panel if it's VLM model
                        if (data.current_model && data.current_model.includes('VLM')) {
                            document.getElementById('vlmAnalysisPanel').style.display = 'block';
                            showToast('VLM Analysis Panel Active - See bottom-right corner', 'success');
                        }
                    } else {
                        console.log('⚪ SHOPLIFTING DETECTION: DISABLED');
                        console.log('💡 Toggle ON to start monitoring');
                        // Hide VLM panel
                        document.getElementById('vlmAnalysisPanel').style.display = 'none';
                    }
                    console.log('='.repeat(80));
                    
                    if (!data.model_loaded && data.enabled) {
                        alert('Shoplifting model not loaded!' + String.fromCharCode(10) + String.fromCharCode(10) + 'To enable:' + String.fromCharCode(10) + '1. Download model from: https://github.com/1amitos1/Shoplifting-Detection' + String.fromCharCode(10) + '2. Place at: data/models/shoplifting_model.h5' + String.fromCharCode(10) + '3. Restart server');
                    }
                }
            })
            .catch(err => {
                console.error('Error toggling shoplifting detection:', err);
                alert('Error toggling shoplifting detection');
            });
        }
        
        // Settings Modal Functions
        function openSettings() {
            fetch('/get_shoplifting_settings', { cache: 'no-cache' })
                .then(r => {
                    if (!r.ok) {
                        throw new Error(`HTTP ${r.status}`);
                    }
                    return r.json();
                })
                .then(data => {
                    // Update model selector
                    const modelSelector = document.getElementById('modelSelector');
                    if (!modelSelector) {
                        console.error('Model selector not found!');
                        return;
                    }
                    
                    modelSelector.innerHTML = '';
                    if (data.available_models && data.available_models.length > 0) {
                        data.available_models.forEach(modelName => {
                            const option = document.createElement('option');
                            option.value = modelName;
                            option.textContent = modelName;
                            if (modelName === data.current_model) {
                                option.selected = true;
                            }
                            modelSelector.appendChild(option);
                        });
                        
                        // Force set the value to ensure it's selected
                        if (data.current_model) {
                            modelSelector.value = data.current_model;
                            updateModelDescription(data.current_model);
                        }
                    } else {
                        modelSelector.innerHTML = '<option value="">No models available</option>';
                    }
                    
                    // Update video input source
                    fetch('/get_video_input_status')
                        .then(r => r.json())
                        .then(videoData => {
                            const inputCamera = document.getElementById('inputCamera');
                            const inputVideo = document.getElementById('inputVideo');
                            const videoUploadSection = document.getElementById('videoUploadSection');
                            
                            if (videoData.input_mode === 'video') {
                                inputVideo.checked = true;
                                inputCamera.checked = false;
                                videoUploadSection.style.display = 'block';
                                document.getElementById('videoFileInfo').textContent = 
                                    videoData.video_file ? `Current: ${videoData.video_file}` : 'No video file loaded';
                            } else {
                                inputCamera.checked = true;
                                inputVideo.checked = false;
                                videoUploadSection.style.display = 'none';
                            }
                            
                            // Add change handlers
                            inputCamera.onchange = function() {
                                if (this.checked) {
                                    videoUploadSection.style.display = 'none';
                                    switchToCamera();
                                }
                            };
                            inputVideo.onchange = function() {
                                if (this.checked) {
                                    videoUploadSection.style.display = 'block';
                                }
                            };
                        })
                        .catch(err => console.error('Error fetching video input status:', err));
                    
                    // Update sliders
                    document.getElementById('confidenceSlider').value = data.confidence_threshold || 0.5;
                    document.getElementById('intervalSlider').value = data.detection_interval || 1;
                    updateConfidenceValue(data.confidence_threshold || 0.5);
                    updateIntervalValue(data.detection_interval || 1);
                    
                    // Update new person events toggle
                    fetch('/get_settings')
                        .then(r => r.json())
                        .then(settingsData => {
                            const checkbox = document.getElementById('showNewPersonEvents');
                            const label = document.getElementById('showNewPersonEventsLabel');
                            if (checkbox && settingsData.show_new_person_events !== undefined) {
                                checkbox.checked = settingsData.show_new_person_events;
                                if (label) {
                                    label.textContent = settingsData.show_new_person_events ? 'Enabled' : 'Disabled';
                                }
                                // Set up change handler
                                checkbox.onchange = function() {
                                    if (label) {
                                        label.textContent = this.checked ? 'Enabled' : 'Disabled';
                                    }
                                };
                            }
                        })
                        .catch(err => console.error('Error fetching settings:', err));
                    
                    // Update model selector change handler
                    modelSelector.onchange = function() {
                        updateModelDescription(this.value);
                    };
                    
                    document.getElementById('settingsModal').style.display = 'flex';
                })
                .catch(err => {
                    console.error('Error fetching settings:', err);
                    alert('Error loading settings: ' + err.message);
                    document.getElementById('settingsModal').style.display = 'flex';
                });
        }
        
        function updateModelDescription(modelName) {
            const desc = document.getElementById('modelDescription');
            const descriptions = {
                'YOLOv8 Shoplifting Detection': 'Uses YOLOv8 for direct shoplifting detection. Fast, frame-by-frame analysis. Best for videos with clear shoplifting actions.',
                'SlowFast 3D CNN': 'Uses 3D CNN with slow/fast pathways. Requires ~16 frames. Best for complex actions.',
                'Pose-Based Detection': 'Analyzes body pose and motion patterns. Requires ~8 frames. Good for hand/pocket movements.',
                'Motion-Based Detection': 'Uses optical flow and temporal patterns. Requires ~10 frames. Fast and lightweight.'
            };
            desc.textContent = descriptions[modelName] || 'Select a detection model.';
        }
        
        function closeSettings() {
            document.getElementById('settingsModal').style.display = 'none';
        }
        
        // Manual Events Window Drag Functionality
        let isDragging = false;
        let dragOffsetX = 0;
        let dragOffsetY = 0;
        
        function initManualEventsDrag() {
            const manualWindow = document.getElementById('manualEventsWindow');
            const header = document.getElementById('manualEventsHeader');
            
            if (!header || !manualWindow) return;
            
            header.addEventListener('mousedown', (e) => {
                // Don't drag if clicking the close button
                if (e.target.classList.contains('manual-events-close')) return;
                
                isDragging = true;
                manualWindow.classList.add('dragging');
                
                // Calculate offset from mouse to window top-left
                const rect = manualWindow.getBoundingClientRect();
                dragOffsetX = e.clientX - rect.left;
                dragOffsetY = e.clientY - rect.top;
                
                e.preventDefault();
            });
            
            document.addEventListener('mousemove', (e) => {
                if (!isDragging) return;
                
                // Calculate new position
                let newX = e.clientX - dragOffsetX;
                let newY = e.clientY - dragOffsetY;
                
                // Allow positioning anywhere, even on other monitors
                // No bounds checking - user can place it wherever they want
                manualWindow.style.left = newX + 'px';
                manualWindow.style.top = newY + 'px';
            });
            
            document.addEventListener('mouseup', () => {
                if (isDragging) {
                    isDragging = false;
                    manualWindow.classList.remove('dragging');
                }
            });
        }
        
        function toggleManualEventsWindow() {
            const manualWindow = document.getElementById('manualEventsWindow');
            const overlay = document.getElementById('manualEventsOverlay');
            const isVisible = manualWindow.classList.contains('show');
            
            if (isVisible) {
                manualWindow.classList.remove('show');
                overlay.classList.remove('show');
            } else {
                manualWindow.classList.add('show');
                overlay.classList.add('show');
            }
        }
        
        function closeManualEventsWindow() {
            document.getElementById('manualEventsWindow').classList.remove('show');
            document.getElementById('manualEventsOverlay').classList.remove('show');
        }
        
        function updateConfidenceValue(value) {
            document.getElementById('confidenceValue').textContent = parseFloat(value).toFixed(2);
        }
        
        function updateIntervalValue(value) {
            document.getElementById('intervalValue').textContent = value;
        }
        
        function updateQuickConfidence(value) {
            const val = parseFloat(value);
            document.getElementById('quickConfidenceValue').textContent = val.toFixed(2);
            // Immediately update server
            fetch('/update_shoplifting_settings', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    confidence_threshold: val
                })
            })
            .then(r => r.json())
            .then(data => {
                if (data.success) {
                    console.log('Confidence threshold updated to:', val);
                }
            })
            .catch(err => console.error('Error updating confidence:', err));
        }
        
        function switchDetectionModel(modelName) {
            console.log('Switching to model:', modelName);
            
            // Update model descriptions
            const descriptions = {
                'VLM API Detection (GLM-V)': 'VLM API uses cloud-based AI for accurate detection',
                'YOLOv8 Shoplifting Detection': 'YOLOv8 uses local real-time object detection',
                'SlowFast 3D CNN': 'SlowFast analyzes temporal patterns (requires 64 frames)',
                'Pose-Based Detection': 'Pose-based detects suspicious body movements',
                'Motion-Based Detection': 'Motion-based analyzes movement patterns'
            };
            
            document.getElementById('modelDescription').textContent = descriptions[modelName] || 'Model description';
            
            // Send to server
            fetch('/switch_detection_model', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    model_name: modelName
                })
            })
            .then(r => r.json())
            .then(data => {
                if (data.success) {
                    showToast(`Switched to ${modelName}`, 'success');
                    updateShopliftingStatus();
                    
                    // Show/hide VLM panel based on model
                    const vlmPanel = document.getElementById('vlmAnalysisPanel');
                    if (vlmPanel) {
                        if (modelName.includes('VLM') && shopliftingEnabled) {
                            vlmPanel.style.display = 'block';
                            showToast('VLM Analysis Panel Active - See bottom-right corner', 'info');
                        } else {
                            vlmPanel.style.display = 'none';
                        }
                    }
                } else {
                    showToast(`Failed to switch model: ${data.error || 'Unknown error'}`, 'error');
                    // Revert dropdown selection
                    loadShopliftingSettings();
                }
            })
            .catch(err => {
                console.error('Error switching model:', err);
                showToast('Error switching model', 'error');
                loadShopliftingSettings();
            });
        }
        
        function saveSettings() {
            const confidence = parseFloat(document.getElementById('confidenceSlider').value);
            const interval = parseInt(document.getElementById('intervalSlider').value);
            const modelName = document.getElementById('modelSelector').value;
            const showNewPersonEvents = document.getElementById('showNewPersonEvents').checked;
            
            console.log('Saving settings:', {confidence, interval, modelName, showNewPersonEvents});
            
            // Save shoplifting settings
            fetch('/update_shoplifting_settings', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    confidence_threshold: confidence,
                    detection_interval: interval,
                    model_name: modelName
                })
            })
            .then(r => {
                console.log('Response status:', r.status);
                if (!r.ok) {
                    throw new Error(`HTTP error! status: ${r.status}`);
                }
                return r.json();
            })
            .then(data => {
                console.log('Settings response:', data);
                if (data.success) {
                    // Save new person events setting
                    return fetch('/update_settings', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({
                            show_new_person_events: showNewPersonEvents
                        })
                    })
                    .then(r => {
                        if (!r.ok) {
                            throw new Error(`HTTP error! status: ${r.status}`);
                        }
                        return r.json();
                    })
                    .then(settingsData => {
                        // Combine both responses
                        return {success: settingsData.success, current_model: data.current_model};
                    });
                } else {
                    throw new Error(data.error || 'Failed to save shoplifting settings');
                }
            })
            .then(data => {
                if (data.success) {
                    // Update current model display if model was changed
                    if (data.current_model) {
                        console.log('✓ Model switched to:', data.current_model);
                        // Force refresh settings on next open to ensure consistency
                        // The model should persist on server side
                    }
                    closeSettings();
                    // Show brief confirmation toast with model name
                    const modelMsg = data.current_model ? ` (Model: ${data.current_model})` : '';
                    showToast('Settings saved successfully!' + modelMsg, 'success');
                } else {
                    showToast('Failed to save settings: ' + (data.error || 'Unknown error'), 'error');
                }
            })
            .catch(err => {
                console.error('Error saving settings:', err);
                alert('Error saving settings: ' + err.message);
            });
        }
        
        function loadShopliftingSettings() {
            fetch('/get_shoplifting_settings')
                .then(r => r.json())
                .then(data => {
                    // Update confidence slider
                    if (data.confidence_threshold) {
                        document.getElementById('quickConfidenceSlider').value = data.confidence_threshold;
                        document.getElementById('quickConfidenceValue').textContent = data.confidence_threshold.toFixed(2);
                    }
                    
                    // Update model selector
                    if (data.current_model) {
                        const selector = document.getElementById('detectionModelSelect');
                        if (selector) {
                            selector.value = data.current_model;
                            
                            // Update model description
                            const descriptions = {
                                'VLM API Detection (GLM-V)': 'VLM API uses cloud-based AI for accurate detection',
                                'YOLOv8 Shoplifting Detection': 'YOLOv8 uses local real-time object detection',
                                'SlowFast 3D CNN': 'SlowFast analyzes temporal patterns (requires 64 frames)',
                                'Pose-Based Detection': 'Pose-based detects suspicious body movements',
                                'Motion-Based Detection': 'Motion-based analyzes movement patterns'
                            };
                            document.getElementById('modelDescription').textContent = descriptions[data.current_model] || 'Model description';
                        }
                    }
                    
                    // Populate available models in dropdown
                    if (data.available_models && data.available_models.length > 0) {
                        const selector = document.getElementById('detectionModelSelect');
                        if (selector) {
                            // Clear existing options
                            selector.innerHTML = '';
                            
                            // Add available models
                            data.available_models.forEach(model => {
                                const option = document.createElement('option');
                                option.value = model;
                                
                                // Add emojis for different models
                                if (model.includes('VLM')) {
                                    option.textContent = '🌐 ' + model.replace('VLM API Detection (GLM-V)', 'VLM API (GLM-V)');
                                } else if (model.includes('YOLOv8')) {
                                    option.textContent = '🔍 ' + model.replace('YOLOv8 Shoplifting Detection', 'YOLOv8 Local');
                                } else if (model.includes('SlowFast')) {
                                    option.textContent = '⚡ SlowFast 3D CNN';
                                } else if (model.includes('Pose')) {
                                    option.textContent = '🧍 Pose-Based';
                                } else if (model.includes('Motion')) {
                                    option.textContent = '🏃 Motion-Based';
                                } else {
                                    option.textContent = model;
                                }
                                
                                selector.appendChild(option);
                            });
                            
                            // Set current model as selected
                            selector.value = data.current_model;
                            
                            // Show VLM panel if VLM is the current model and shoplifting is enabled
                            if (data.current_model && data.current_model.includes('VLM') && shopliftingEnabled) {
                                const vlmPanel = document.getElementById('vlmAnalysisPanel');
                                if (vlmPanel) {
                                    vlmPanel.style.display = 'block';
                                }
                            }
                        }
                    }
                })
                .catch(err => console.error('Error loading shoplifting settings:', err));
        }
        
        // Add change handler for new person events checkbox
        document.addEventListener('DOMContentLoaded', function() {
            const checkbox = document.getElementById('showNewPersonEvents');
            if (checkbox) {
                checkbox.addEventListener('change', function() {
                    const label = document.getElementById('showNewPersonEventsLabel');
                    if (label) {
                        label.textContent = this.checked ? 'Enabled' : 'Disabled';
                    }
                });
            }
            
            // Load shoplifting settings on page load
            loadShopliftingSettings();
        });
        
        // Close settings modal on Escape key
        document.addEventListener('keydown', function(e) {
            if (e.key === 'Escape') {
                closeSettings();
                closeNameModal();
            }
        });
        
        // Close settings modal when clicking outside
        document.getElementById('settingsModal').addEventListener('click', function(e) {
            if (e.target === this) {
                closeSettings();
            }
        });
        
        // Toast notification system
        function showToast(message, type = 'success') {
            const container = document.getElementById('toastContainer');
            const toast = document.createElement('div');
            toast.className = `toast ${type}`;
            
            const icons = {
                success: '✓',
                error: '×',
                warning: '!'
            };
            
            toast.innerHTML = `
                <span class="toast-icon">${icons[type] || 'i'}</span>
                <span>${message}</span>
            `;
            
            container.appendChild(toast);
            
            // Auto remove after 3 seconds
            setTimeout(() => {
                toast.style.animation = 'slideIn 0.3s ease-out reverse';
                setTimeout(() => {
                    if (toast.parentNode) {
                        toast.parentNode.removeChild(toast);
                    }
                }, 300);
            }, 3000);
        }
        
        // Video file upload functions
        function uploadVideoFile() {
            const fileInput = document.getElementById('videoFileInput');
            const file = fileInput.files[0];
            
            if (!file) {
                showToast('Please select a video file first', 'warning');
                return;
            }
            
            // Check file size (limit to 500MB)
            if (file.size > 500 * 1024 * 1024) {
                showToast('Video file too large. Maximum size is 500MB', 'error');
                return;
            }
            
            const formData = new FormData();
            formData.append('video', file);
            
            showToast('Uploading video file...', 'warning');
            
            fetch('/upload_video', {
                method: 'POST',
                body: formData
            })
            .then(r => r.json())
            .then(data => {
                if (data.success) {
                    showToast('Video uploaded successfully! Switching to video mode...', 'success');
                    document.getElementById('videoFileInfo').textContent = `Current: ${data.filename}`;
                    // Reload page to switch to video
                    setTimeout(() => location.reload(), 1500);
                } else {
                    showToast('Failed to upload video: ' + (data.error || 'Unknown error'), 'error');
                }
            })
            .catch(err => {
                console.error('Error uploading video:', err);
                showToast('Error uploading video: ' + err.message, 'error');
            });
        }
        
        function switchToCamera() {
            fetch('/switch_to_camera', {
                method: 'POST'
            })
            .then(r => r.json())
            .then(data => {
                if (data.success) {
                    showToast('Switched to webcam. Reloading...', 'success');
                    setTimeout(() => location.reload(), 1000);
                } else {
                    showToast('Failed to switch to camera: ' + (data.error || 'Unknown error'), 'error');
                }
            })
            .catch(err => {
                console.error('Error switching to camera:', err);
                showToast('Error switching to camera: ' + err.message, 'error');
            });
        }
        
        // Reset system function
        function resetSystem() {
            if (!confirm('WARNING: This will permanently delete ALL data!' + String.fromCharCode(10) + String.fromCharCode(10) + '- All people in database' + String.fromCharCode(10) + '- All evidence files' + String.fromCharCode(10) + '- All recordings' + String.fromCharCode(10) + '- All notifications' + String.fromCharCode(10) + '- All shoplifting alerts' + String.fromCharCode(10) + String.fromCharCode(10) + 'This cannot be undone! Are you sure?')) {
                return;
            }
            
            if (!confirm('Are you ABSOLUTELY sure? This will wipe everything and start from zero.')) {
                return;
            }
            
            showToast('Resetting system...', 'warning');
            
            fetch('/reset_system', {
                method: 'POST'
            })
            .then(r => r.json())
            .then(data => {
                if (data.success) {
                    showToast('System reset successfully! Reloading...', 'success');
                    setTimeout(() => location.reload(), 2000);
                } else {
                    showToast('Failed to reset system: ' + (data.error || 'Unknown error'), 'error');
                }
            })
            .catch(err => {
                console.error('Error resetting system:', err);
                showToast('Error resetting system: ' + err.message, 'error');
            });
        }
        
        function showShopliftingAlert(personId, confidence) {
            const alertDiv = document.getElementById('shopliftingAlert');
            const details = document.getElementById('alertDetails');
            details.textContent = `Offender ID: ${personId} | Confidence: ${(confidence * 100).toFixed(1)}% | Evidence recorded`;
            alertDiv.style.display = 'block';
            
            // Update detection count
            const countEl = document.getElementById('detectionCount');
            countEl.textContent = parseInt(countEl.textContent) + 1;
            
            // Auto-hide after 15 seconds
            setTimeout(() => {
                alertDiv.style.display = 'none';
            }, 15000);
        }
        
        // Update dashboard stats
        function updateDashboardStats() {
            fetch('/dashboard_stats')
                .then(r => r.json())
                .then(data => {
                    const detectionEl = document.getElementById('detectionCount');
                    if (detectionEl) {
                        detectionEl.textContent = data.detections || 0;
                    }
                })
                .catch(err => console.error('Error fetching dashboard stats:', err));
        }
        
        // Update dashboard stats every 5 seconds
        setInterval(updateDashboardStats, 5000);
        updateDashboardStats();
        
        // Quick settings panel functions
        function toggleQuickSettings() {
            const panel = document.getElementById('quickSettingsPanel');
            if (panel.style.display === 'none') {
                panel.style.display = 'block';
            } else {
                panel.style.display = 'none';
            }
        }
        
        function closeQuickSettings() {
            document.getElementById('quickSettingsPanel').style.display = 'none';
        }
        
        // Close quick settings when clicking outside
        document.addEventListener('click', function(e) {
            const panel = document.getElementById('quickSettingsPanel');
            const settingsBtn = e.target.closest('button[onclick="toggleQuickSettings()"]');
            if (!panel.contains(e.target) && !settingsBtn && panel.style.display === 'block') {
                panel.style.display = 'none';
            }
        });
        
        // Notification system
        let notifications = [];
        let lastNotificationId = 0;
        let currentFilter = 'all';
        
        function filterEvents(type) {
            currentFilter = type;
            // Update filter buttons
            document.querySelectorAll('.filter-btn').forEach(btn => {
                btn.classList.remove('active');
            });
            
            // Map filter types to button IDs
            const filterIdMap = {
                'all': 'filterAll',
                'shoplifting': 'filterShoplifting',
                'new_person': 'filterNewPerson',
                'offender': 'filterOffender'
            };
            
            const buttonId = filterIdMap[type] || 'filterAll';
            const button = document.getElementById(buttonId);
            if (button) {
                button.classList.add('active');
            }
            
            renderNotifications();
        }
        
        function formatTime(timestamp) {
            const date = new Date(timestamp * 1000);
            const now = new Date();
            const diff = now - date;
            
            if (diff < 60000) return 'Just now';
            if (diff < 3600000) return Math.floor(diff / 60000) + 'm ago';
            if (diff < 86400000) return Math.floor(diff / 3600000) + 'h ago';
            return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'});
        }
        
        function renderNotifications() {
            const container = document.getElementById('notificationsList');
            const countEl = document.getElementById('notificationCount');
            
            // Filter notifications based on current filter
            let filteredNotifications = notifications;
            if (currentFilter !== 'all') {
                filteredNotifications = notifications.filter(n => n.type === currentFilter);
            }
            
            if (filteredNotifications.length === 0) {
                container.innerHTML = '<div class="empty-notifications">No events yet</div>';
                countEl.textContent = '0';
                return;
            }
            
            countEl.textContent = filteredNotifications.length;
            container.innerHTML = filteredNotifications.map(notif => {
                let icon = '●';
                let className = 'notification-item';
                let title = '';
                
                if (notif.type === 'shoplifting') {
                    icon = '!';
                    className += ' shoplifting-detected';
                    title = 'Shoplifting Detected';
                } else if (notif.type === 'offender') {
                    icon = '●';
                    className += ' offender-detected';
                    title = 'Known Offender Detected';
                } else if (notif.type === 'new_person') {
                    icon = '+';
                    className += ' new-person';
                    title = 'New Person Detected';
                }
                
                // Show face image for shoplifting incidents
                let faceImageHtml = '';
                if (notif.type === 'shoplifting' && notif.face_image_url) {
                    faceImageHtml = `<img src="${notif.face_image_url}?t=${Date.now()}" style="width: 48px; height: 48px; border-radius: 8px; object-fit: cover; margin-right: 12px; border: 2px solid #FF3B30;" onerror="this.style.display='none'">`;
                }
                
                return `
                    <div class="${className}" onclick="openNotificationDetails('${notif.id}')">
                        <div class="notification-badge"></div>
                        <div class="notification-content">
                            <div class="notification-icon">${icon}</div>
                            ${faceImageHtml}
                            <div class="notification-text">
                                <div class="notification-title-text">${title}</div>
                                <div class="notification-details">
                                    ${notif.person_name || 'Person ID: ' + notif.person_id}<br>
                                    ${notif.details || ''}
                                </div>
                                <div class="notification-time">${formatTime(notif.timestamp)}</div>
                            </div>
                        </div>
                    </div>
                `;
            }).join('');
        }
        
        function openNotificationDetails(notificationId) {
            const notif = notifications.find(n => n.id === notificationId);
            if (!notif) return;
            
            if (notif.type === 'shoplifting') {
                // Show evidence
                window.location.href = '/evidence?incident=' + notif.incident_id;
            } else {
                // Show person profile
                window.location.href = '/person_details/' + notif.person_id;
            }
        }
        
        function updateNotifications() {
            fetch('/get_notifications')
                .then(r => r.json())
                .then(data => {
                    if (data.notifications && data.notifications.length > 0) {
                        // Only add new notifications
                        const newNotifications = data.notifications.filter(n => {
                            return !notifications.find(existing => existing.id === n.id);
                        });
                        
                        if (newNotifications.length > 0) {
                            notifications = [...newNotifications, ...notifications].slice(0, 50); // Keep last 50
                            renderNotifications();
                        }
                    }
                })
                .catch(err => console.error('Error fetching notifications:', err));
        }
        
        // Update notifications every 2 seconds
        setInterval(updateNotifications, 2000);
        updateNotifications();
        
        // Make function globally accessible
        window.openNotificationDetails = openNotificationDetails;
        
        function closeAlert() {
            document.getElementById('shopliftingAlert').style.display = 'none';
        }
        
        // Make function globally accessible
        window.closeAlert = closeAlert;
        
        // Track which incidents have been shown to prevent spam
        let shownIncidentIds = new Set();
        
        // Check for shoplifting alerts periodically (only show NEW incidents)
        setInterval(() => {
            if (shopliftingEnabled) {
                fetch('/get_shoplifting_status')
                    .then(r => r.json())
                    .then(data => {
                        if (data.recent_alerts && data.recent_alerts.length > 0) {
                            // Only show alerts for incidents we haven't shown yet
                            for (const alert of data.recent_alerts) {
                                const incidentId = alert.incident_id || alert.timestamp;
                                if (alert.detected && !shownIncidentIds.has(incidentId)) {
                                    shownIncidentIds.add(incidentId);
                                    showShopliftingAlert(alert.person_id, alert.confidence);
                                    break; // Only show one at a time
                                }
                            }
                        }
                    })
                    .catch(err => console.error('Error checking alerts:', err));
            }
        }, 2000); // Check every 2 seconds
        
        // Initialize shoplifting status
        updateShopliftingStatus();
        setInterval(updateShopliftingStatus, 5000); // Update status every 5 seconds
        
        // VLM Analysis Panel
        function toggleVlmPanel() {
            const panel = document.getElementById('vlmAnalysisPanel');
            panel.style.display = panel.style.display === 'none' ? 'block' : 'none';
        }
        
        function dismissAlert() {
            const banner = document.getElementById('staffAlertBanner');
            banner.style.display = 'none';
        }
        
        function showStaffAlert(description) {
            const banner = document.getElementById('staffAlertBanner');
            const descEl = document.getElementById('alertDescription');
            descEl.textContent = description || 'Item placed into bag/pocket/coat - Review footage';
            banner.style.display = 'block';
            
            // Play alert sound (optional - can add audio element)
            console.log('🚨 STAFF ALERT:', description);
            
            // Auto-dismiss after 30 seconds
            setTimeout(() => {
                if (banner.style.display === 'block') {
                    banner.style.display = 'none';
                }
            }, 30000);
        }
        
        function updateVlmAnalysis() {
            fetch('/get_vlm_analysis')
                .then(r => r.json())
                .then(data => {
                    if (data.success && data.analysis) {
                        const analysis = data.analysis;
                        const panel = document.getElementById('vlmAnalysisPanel');
                        
                        // Show panel if shoplifting is enabled (always show when VLM is the model)
                        // Check if current model is VLM by looking at the dropdown
                        const modelSelector = document.getElementById('detectionModelSelect');
                        const isVlmModel = modelSelector && modelSelector.value && modelSelector.value.includes('VLM');
                        
                        if (shopliftingEnabled && isVlmModel) {
                            panel.style.display = 'block';
                        } else if (!shopliftingEnabled) {
                            panel.style.display = 'none';
                        }
                        
                        // Update connection indicator
                        const indicator = document.getElementById('vlmConnectionIndicator');
                        if (analysis.connection_status === 'active') {
                            indicator.style.background = '#34C759';
                        } else if (analysis.connection_status === 'error') {
                            indicator.style.background = '#FF3B30';
                        } else {
                            indicator.style.background = '#666';
                        }
                        
                        // Update detection pipeline visual
                        // CONTINUOUS MONITORING MODE - No risk gating
                        
                        // Pipeline stage 1: Monitor (always active)
                        document.getElementById('pipelineMonitor').style.background = '#34C759';
                        document.getElementById('pipelineMonitor').style.color = '#000';
                        
                        // Pipeline stage 2: Motion (active if person detected)
                        const motionActive = analysis.person_id !== null;
                        document.getElementById('pipelineMotion').style.background = motionActive ? '#34C759' : '#666';
                        document.getElementById('pipelineMotion').style.color = motionActive ? '#000' : '#8e8e93';
                        
                        // Pipeline stage 3: Clips (active when creating overlapping clips)
                        const clipsEl = document.getElementById('pipelineRisk');
                        if (motionActive && analysis.connection_status === 'active') {
                            clipsEl.style.background = '#00f5ff';
                            clipsEl.style.color = '#fff';
                        } else if (motionActive) {
                            clipsEl.style.background = '#5AC8FA';
                            clipsEl.style.color = '#000';
                        } else {
                            clipsEl.style.background = '#666';
                            clipsEl.style.color = '#8e8e93';
                        }
                        clipsEl.textContent = '📹 Clips';
                        
                        // Pipeline stage 4: VLM (active when analyzing)
                        const vlmActive = motionActive && analysis.connection_status === 'active';
                        document.getElementById('pipelineVLM').style.background = vlmActive ? '#00f5ff' : '#666';
                        document.getElementById('pipelineVLM').style.color = vlmActive ? '#fff' : '#8e8e93';
                        
                        // Update person info
                        document.getElementById('vlmPersonInfo').textContent = 
                            `Person: ${analysis.person_id !== null ? analysis.person_id : '-'}`;
                        
                        // Update active clips count (5 overlapping clips per analysis)
                        const activeClips = vlmActive ? 5 : 0;
                        document.getElementById('vlmActiveClips').textContent = activeClips;
                        document.getElementById('vlmCoverageInfo').textContent = 
                            activeClips > 0 ? 'Analyzing 5 overlapping clips' : 'Ready - continuous monitoring';
                        
                        // Update detection result
                        const detectionEl = document.getElementById('vlmDetection');
                        if (analysis.detected) {
                            detectionEl.textContent = '🚨 Item Concealment!';
                            detectionEl.style.color = '#FF3B30';
                            
                            // Trigger staff alert
                            const alertDesc = analysis.reason ? analysis.reason.substring(0, 100) : 'Item placed into bag/pocket/coat';
                            showStaffAlert(alertDesc);
                        } else if (vlmActive) {
                            detectionEl.textContent = '🔍 Analyzing...';
                            detectionEl.style.color = '#00f5ff';
                        } else {
                            detectionEl.textContent = '✅ Monitoring';
                            detectionEl.style.color = '#34C759';
                        }
                        
                        // Update confidence
                        const confidence = Math.round((analysis.confidence || 0) * 100);
                        document.getElementById('vlmConfidence').textContent = `${confidence}%`;
                        
                        // Update reasoning
                        document.getElementById('vlmReason').textContent = analysis.reason || 'Monitoring for item handling...';
                        
                        // Update last update time
                        if (analysis.timestamp > 0) {
                            const now = Date.now() / 1000;
                            const secondsAgo = Math.round(now - analysis.timestamp);
                            document.getElementById('vlmLastUpdate').textContent = 
                                `Last update: ${secondsAgo}s ago`;
                        }
                    }
                })
                .catch(err => console.error('VLM update error:', err));
        }
        
        // Update VLM analysis every second
        setInterval(updateVlmAnalysis, 1000);
        updateVlmAnalysis();
        
        // Initialize quick confidence slider
        function initQuickConfidence() {
            fetch('/get_shoplifting_settings', { cache: 'no-cache' })
                .then(r => r.json())
                .then(data => {
                    const slider = document.getElementById('quickConfidenceSlider');
                    const value = document.getElementById('quickConfidenceValue');
                    if (slider && value) {
                        slider.value = data.confidence_threshold || 0.5;
                        value.textContent = (data.confidence_threshold || 0.5).toFixed(2);
                    }
                })
                .catch(err => console.error('Error fetching confidence:', err));
        }
        initQuickConfidence();
        setInterval(initQuickConfidence, 10000); // Update every 10 seconds
        
        // Make functions globally accessible (moved to end to ensure all functions are defined)
        window.toggleShoplifting = toggleShoplifting;
        window.openSettings = openSettings;
        window.closeSettings = closeSettings;
        window.saveSettings = saveSettings;
        window.updateConfidenceValue = updateConfidenceValue;
        window.updateIntervalValue = updateIntervalValue;
        window.updateQuickConfidence = updateQuickConfidence;
        window.filterEvents = filterEvents;
        // Manual Event Triggering
        async function triggerManualEvent(eventType, overridePersonId = null) {
            const personIdInput = document.getElementById('manualEventPersonId');
            
            // Use override from keyboard shortcut if provided, otherwise use input field
            const personId = overridePersonId || personIdInput.value.trim() || null;
            
            try {
                const response = await fetch('/trigger_manual_event', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        event_type: eventType,
                        person_id: personId
                    })
                });
                
                const data = await response.json();
                
                if (data.success) {
                    personIdInput.value = '';  // Clear input
                    // Refresh notifications
                    updateNotifications();
                    // No toast notification - event appears in notifications sidebar
                } else {
                    showToast('✗ ' + (data.error || 'Failed to create event'), 'error');
                }
            } catch (error) {
                console.error('Error triggering manual event:', error);
                showToast('✗ Failed to create event', 'error');
            }
        }
        
        // Keyboard shortcuts for manual events with number buffer (silent - no visual feedback)
        let numberBuffer = '';
        let numberBufferTimeout = null;
        
        document.addEventListener('keydown', function(e) {
            // Only trigger if not typing in an input field
            if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') {
                // If typing in the manual event input, clear buffer
                if (e.target.id === 'manualEventPersonId' && numberBuffer) {
                    numberBuffer = '';
                    clearTimeout(numberBufferTimeout);
                }
                return;
            }
            
            // Check if it's a number key (0-9)
            if (/^[0-9]$/.test(e.key)) {
                numberBuffer += e.key;
                
                // Clear buffer after 3 seconds of no input
                clearTimeout(numberBufferTimeout);
                numberBufferTimeout = setTimeout(() => {
                    numberBuffer = '';
                }, 3000);
                
                e.preventDefault();
                return;
            }
            
            // S = Shoplifting
            if (e.key.toLowerCase() === 's') {
                e.preventDefault();
                const personId = numberBuffer || null;
                triggerManualEvent('shoplifting', personId);
                numberBuffer = '';
                clearTimeout(numberBufferTimeout);
            }
            // O = Offender
            else if (e.key.toLowerCase() === 'o') {
                e.preventDefault();
                const personId = numberBuffer || null;
                triggerManualEvent('offender', personId);
                numberBuffer = '';
                clearTimeout(numberBufferTimeout);
            }
            // N = New Person
            else if (e.key.toLowerCase() === 'n') {
                e.preventDefault();
                const personId = numberBuffer || null;
                triggerManualEvent('new_person', personId);
                numberBuffer = '';
                clearTimeout(numberBufferTimeout);
            }
            // Escape or Backspace to clear buffer
            else if (e.key === 'Escape' || e.key === 'Backspace') {
                if (numberBuffer) {
                    numberBuffer = '';
                    clearTimeout(numberBufferTimeout);
                    e.preventDefault();
                }
            }
        });
        
        window.triggerManualEvent = triggerManualEvent;
        window.toggleManualEventsWindow = toggleManualEventsWindow;
        window.closeManualEventsWindow = closeManualEventsWindow;
        window.initManualEventsDrag = initManualEventsDrag;
        window.toggleRecording = toggleRecording;
        window.retryCamera = retryCamera;
        window.handleVideoError = handleVideoError;
        window.handleVideoLoad = handleVideoLoad;
        window.showToast = showToast;
        window.uploadVideoFile = uploadVideoFile;
        window.switchToCamera = switchToCamera;
        window.resetSystem = resetSystem;
    </script>
    
</body>
</html>
"""


class TrackingServer:
    """Web server for person tracking system"""
    
    def __init__(self, host='0.0.0.0', port=5001):
        self.host = host
        self.port = port
        self.app = Flask(__name__)
        self.socketio = SocketIO(self.app, cors_allowed_origins="*")
        
        # Initialize tracking system
        print("Initializing Person Tracking System...")
        self.database = PersonDatabase()
        self.store_database = StoreDatabase()
        self.detector = PersonDetector()
        self.tracker = PersonTracker()
        self.face_recognizer = FaceRecognizer(self.database)
        self.visualizer = Visualizer()
        # Use multi-model detector instead of single model
        self.shoplifting_detector = MultiModelShopliftingDetector(enabled=config.SHOPLIFTING_DETECTION_ENABLED)
        
        self.track_to_person = {}
        self.frame_count = 0
        self.fps = 0
        self.fps_start_time = time.time()
        self.fps_frame_count = 0
        
        # Track bounding boxes for click detection
        self.current_tracks = []  # Store current tracks with bboxes
        
        # Shoplifting detection state
        self.shoplifting_alerts = []  # Store recent shoplifting alerts
        self.shoplifting_incidents = []  # Store unique incidents (one per detection event)
        self.last_shown_incident_id = 0  # Track which incidents have been shown in banner
        
        # Notifications system
        self.notifications = []  # Store all events/notifications
        self.notification_id_counter = 0
        self.known_offenders = set()  # Track person IDs who have shoplifted before
        self.show_new_person_events = True  # Setting to show/hide new person detected events
        
        # Auto-recording for shoplifting incidents (separate from manual recording)
        self.shoplifting_recordings = {}  # incident_id -> {writer, path, start_time, frames}
        self.shoplifting_recording_buffer = deque(maxlen=90)  # Store last 3 seconds at 30fps
        
        # Recording state
        self.recording_enabled = False
        self.video_writer = None  # VideoWriter for saving recordings
        self.recording_start_time = None
        self.current_recording_path = None
        self.recordings = []  # List of recording metadata: {path, start_time, end_time, people_involved}
        
        # Evidence storage
        self.evidence_files = []  # List of evidence: {type, path, timestamp, person_ids, incident_id, metadata}
        
        # Camera/Video input
        self.cap = None
        self.frame_lock = threading.Lock()
        self.current_frame = None
        self.video_file_path = None  # Path to uploaded video file
        self.input_mode = 'camera'  # 'camera' or 'video'
        self.camera_orientation = 0  # 0, 90, 180, 270 degrees
        self.current_camera_index = config.CAMERA_INDEX  # Current active camera index
        self.video_loop = True  # Loop video when it ends
        
        # Setup routes
        self.setup_routes()
        
    def setup_routes(self):
        """Setup Flask routes"""
        
        @self.app.route('/')
        def index():
            return render_template_string(HTML_TEMPLATE)
        
        @self.app.route('/video_feed')
        def video_feed():
            """Video streaming route"""
            # Optional: Validate access key if provided (for mobile app security)
            access_key = request.args.get('access_key')
            if access_key:
                person = self.store_database.get_person_by_access_key(access_key)
                if not person or not person['is_active']:
                    return "Unauthorized", 401
            
            return Response(self.generate_frames(),
                          mimetype='multipart/x-mixed-replace; boundary=frame')
        
        @self.app.route('/stats')
        def stats():
            """Get statistics"""
            return jsonify({
                'fps': self.fps,
                'tracks': len(self.track_to_person),
                'frame': self.frame_count
            })
        
        @self.app.route('/get_video_input_status', methods=['GET'])
        def get_video_input_status():
            """Get current video input status"""
            return jsonify({
                'input_mode': self.input_mode,
                'video_file': self.video_file_path.split('/')[-1] if self.video_file_path else None
            })
        
        @self.app.route('/upload_video', methods=['POST'])
        def upload_video():
            """Upload and switch to video file"""
            try:
                if 'video' not in request.files:
                    return jsonify({'success': False, 'error': 'No video file provided'}), 400
                
                file = request.files['video']
                if file.filename == '':
                    return jsonify({'success': False, 'error': 'No file selected'}), 400
                
                # Check file extension (support common CCTV formats)
                allowed_extensions = {'.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv', '.webm', '.m4v', '.mpg', '.mpeg', '.3gp', '.mts', '.m2ts'}
                file_ext = Path(file.filename).suffix.lower()
                
                if file_ext not in allowed_extensions:
                    return jsonify({
                        'success': False, 
                        'error': f'Unsupported file format: {file_ext}. Supported formats: MP4, AVI, MOV, MKV, WMV, FLV, WEBM, M4V, MPG, MPEG, 3GP, MTS, M2TS'
                    }), 400
                
                # Save uploaded video
                uploads_dir = config.DATA_DIR / 'uploads'
                uploads_dir.mkdir(exist_ok=True)
                
                filename = f"video_{int(time.time())}_{file.filename}"
                filepath = uploads_dir / filename
                file.save(str(filepath))
                
                print(f"📹 Video uploaded: {filename} ({file_ext} format)")
                
                # Verify video can be opened by OpenCV
                test_cap = cv2.VideoCapture(str(filepath))
                if not test_cap.isOpened():
                    test_cap.release()
                    filepath.unlink()  # Delete invalid file
                    return jsonify({
                        'success': False,
                        'error': f'Cannot open video file. The file may be corrupted or in an unsupported codec. Try converting to MP4 (H.264) format.'
                    }), 400
                
                # Get video info
                fps = test_cap.get(cv2.CAP_PROP_FPS)
                frame_count = int(test_cap.get(cv2.CAP_PROP_FRAME_COUNT))
                width = int(test_cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(test_cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                duration = frame_count / fps if fps > 0 else 0
                test_cap.release()
                
                print(f"📹 Video info: {width}x{height}, {fps:.1f} fps, {duration:.1f}s duration, {frame_count} frames")
                
                # Switch to video mode
                self.video_file_path = str(filepath)
                self.input_mode = 'video'
                
                # Restart camera loop with video
                self._restart_video_input()
                
                print(f"✅ Video uploaded and switched: {filename}")
                return jsonify({
                    'success': True,
                    'filename': filename,
                    'message': f'Video uploaded successfully ({width}x{height}, {duration:.1f}s)'
                })
            except Exception as e:
                print(f"Error uploading video: {e}")
                import traceback
                traceback.print_exc()
                return jsonify({'success': False, 'error': str(e)}), 500
        
        @self.app.route('/switch_to_camera', methods=['POST'])
        def switch_to_camera():
            """Switch back to webcam"""
            try:
                self.video_file_path = None
                self.input_mode = 'camera'
                
                # Restart camera loop with webcam
                self._restart_video_input()
                
                print("✓ Switched to webcam")
                return jsonify({'success': True, 'message': 'Switched to webcam'})
            except Exception as e:
                print(f"Error switching to camera: {e}")
                return jsonify({'success': False, 'error': str(e)}), 500
        
        # Remove the nested function - we'll add it as a class method instead
        
        @self.app.route('/toggle_shoplifting', methods=['POST'])
        def toggle_shoplifting():
            """Toggle shoplifting detection on/off"""
            import json as json_lib
            data = json_lib.loads(request.data)
            enabled = data.get('enabled', False)
            
            self.shoplifting_detector.set_enabled(enabled)
            current_model = self.shoplifting_detector.get_current_model()
            model_functional = current_model is not None and current_model.model_loaded
            return jsonify({
                'success': True,
                'enabled': self.shoplifting_detector.is_enabled(),
                'model_loaded': model_functional,
                'current_model': self.shoplifting_detector.current_model_name
            })
        
        @self.app.route('/api/camera/rotate', methods=['POST'])
        def rotate_camera():
            """Rotate camera orientation"""
            try:
                data = request.json
                orientation = data.get('orientation', 0)
                
                # Validate orientation
                if orientation not in [0, 90, 180, 270]:
                    return jsonify({'success': False, 'error': 'Invalid orientation'})
                
                self.camera_orientation = orientation
                
                # Update database if camera is configured in store
                store_data = self.store_database.get_first_store()
                if store_data:
                    cameras = self.store_database.get_cameras(store_data['id'])
                    # Find camera with current index and update
                    for cam in cameras:
                        if cam['camera_index'] == self.current_camera_index:
                            self.store_database.update_camera(
                                cam['id'],
                                orientation=orientation
                            )
                            break
                
                return jsonify({'success': True, 'orientation': orientation})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})
        
        @self.app.route('/api/camera/switch', methods=['POST'])
        def switch_camera():
            """Switch to a different camera"""
            try:
                data = request.json
                camera_index = data.get('camera_index', 0)
                
                self.current_camera_index = camera_index
                
                # Get orientation from database if available
                orientation = 0
                store_data = self.store_database.get_first_store()
                if store_data:
                    cameras = self.store_database.get_cameras(store_data['id'])
                    for cam in cameras:
                        if cam['camera_index'] == camera_index:
                            orientation = cam['orientation']
                            break
                
                self.camera_orientation = orientation
                
                # Restart video input with new camera
                self._restart_video_input()
                
                return jsonify({
                    'success': True,
                    'camera_index': camera_index,
                    'orientation': orientation
                })
            except Exception as e:
                import traceback
                traceback.print_exc()
                return jsonify({'success': False, 'error': str(e)})
        
        @self.app.route('/get_vlm_analysis', methods=['GET'])
        def get_vlm_analysis():
            """Get latest VLM analysis for UI display"""
            try:
                analysis = self.shoplifting_detector.get_latest_vlm_analysis()
                return jsonify({
                    'success': True,
                    'analysis': analysis
                })
            except Exception as e:
                return jsonify({
                    'success': False,
                    'error': str(e)
                })
        
        @self.app.route('/get_shoplifting_status', methods=['GET'])
        def get_shoplifting_status():
            """Get shoplifting detection status"""
            current_model = self.shoplifting_detector.get_current_model()
            model_functional = current_model is not None and current_model.model_loaded
            
            # Clean up incidents for deleted persons
            if hasattr(self, 'shoplifting_incidents') and hasattr(self.database, 'get_person'):
                valid_incidents = []
                for incident in self.shoplifting_incidents:
                    person_id = incident.get('person_id')
                    if person_id:
                        person_exists = self.database.get_person(person_id) is not None
                        if person_exists:
                            valid_incidents.append(incident)
                    else:
                        valid_incidents.append(incident)
                self.shoplifting_incidents = valid_incidents
            
            # Only return NEW incidents (not yet shown) - prevents spam
            new_incidents = []
            if hasattr(self, 'shoplifting_incidents'):
                for incident in self.shoplifting_incidents:
                    if incident.get('incident_id', 0) > self.last_shown_incident_id:
                        new_incidents.append({
                            'person_id': incident.get('person_id'),
                            'confidence': incident.get('confidence'),
                            'detected': True,
                            'timestamp': incident.get('timestamp'),
                            'incident_id': incident.get('incident_id')
                        })
                        # Update last shown ID
                        self.last_shown_incident_id = max(self.last_shown_incident_id, incident.get('incident_id', 0))
            
            return jsonify({
                'enabled': self.shoplifting_detector.is_enabled(),
                'model_loaded': model_functional,
                'current_model': self.shoplifting_detector.current_model_name,
                'recent_alerts': new_incidents  # Only NEW incidents
            })
        
        @self.app.route('/get_shoplifting_settings', methods=['GET'])
        def get_shoplifting_settings():
            """Get shoplifting detection settings"""
            current_model = self.shoplifting_detector.get_current_model()
            return jsonify({
                'confidence_threshold': current_model.confidence_threshold if current_model else 0.5,
                'detection_interval': config.SHOPLIFTING_DETECTION_INTERVAL,
                'current_model': self.shoplifting_detector.current_model_name,
                'available_models': self.shoplifting_detector.get_available_models(),
                'model_settings': {
                    name: self.shoplifting_detector.get_model_settings(name)
                    for name in self.shoplifting_detector.get_available_models()
                }
            })
        
        @self.app.route('/update_shoplifting_settings', methods=['POST'])
        def update_shoplifting_settings():
            """Update shoplifting detection settings"""
            try:
                import json as json_lib
                
                # Get JSON data from request
                if not request.data:
                    return jsonify({'success': False, 'error': 'No data provided'}), 400
                
                try:
                    data = json_lib.loads(request.data)
                except json_lib.JSONDecodeError as e:
                    print(f"JSON decode error: {e}")
                    return jsonify({'success': False, 'error': f'Invalid JSON: {str(e)}'}), 400
                
                confidence_threshold = data.get('confidence_threshold')
                detection_interval = data.get('detection_interval')
                model_name = data.get('model_name')
                
                # Switch model if requested
                if model_name:
                    if self.shoplifting_detector.set_model(model_name):
                        print(f"✓ Switched to model: {model_name}")
                    else:
                        return jsonify({'success': False, 'error': f'Model {model_name} not available'}), 400
                
                current_model = self.shoplifting_detector.get_current_model()
                if not current_model:
                    return jsonify({'success': False, 'error': 'No model available'}), 400
                
                if confidence_threshold is not None:
                    try:
                        # Validate range
                        confidence_threshold = max(0.1, min(1.0, float(confidence_threshold)))
                        current_model.set_threshold(confidence_threshold)
                        print(f"✓ Updated {current_model.model_name} confidence threshold to {confidence_threshold}")
                    except (ValueError, TypeError) as e:
                        print(f"Error updating confidence threshold: {e}")
                        return jsonify({'success': False, 'error': f'Invalid confidence_threshold: {str(e)}'}), 400
                
                if detection_interval is not None:
                    try:
                        # Validate range
                        detection_interval = max(1, min(30, int(detection_interval)))
                        # Update config (this will require restart to fully take effect, but we can update the current session)
                        config.SHOPLIFTING_DETECTION_INTERVAL = detection_interval
                        print(f"✓ Updated shoplifting detection interval to {detection_interval}")
                    except (ValueError, TypeError) as e:
                        print(f"Error updating detection interval: {e}")
                        return jsonify({'success': False, 'error': f'Invalid detection_interval: {str(e)}'}), 400
                
                return jsonify({
                    'success': True,
                    'confidence_threshold': current_model.confidence_threshold,
                    'detection_interval': config.SHOPLIFTING_DETECTION_INTERVAL,
                    'current_model': self.shoplifting_detector.current_model_name
                })
            except Exception as e:
                print(f"Error in update_shoplifting_settings: {e}")
                import traceback
                traceback.print_exc()
                return jsonify({'success': False, 'error': str(e)}), 500
        
        @self.app.route('/switch_detection_model', methods=['POST'])
        def switch_detection_model():
            """Switch shoplifting detection model"""
            try:
                import json as json_lib
                
                if not request.data:
                    return jsonify({'success': False, 'error': 'No data provided'}), 400
                
                data = json_lib.loads(request.data)
                model_name = data.get('model_name')
                
                if not model_name:
                    return jsonify({'success': False, 'error': 'model_name is required'}), 400
                
                # Check if model is available
                if model_name not in self.shoplifting_detector.get_available_models():
                    return jsonify({'success': False, 'error': f'Model {model_name} not available'}), 400
                
                # Switch model
                if self.shoplifting_detector.set_model(model_name):
                    current_model = self.shoplifting_detector.get_current_model()
                    model_functional = current_model is not None and current_model.model_loaded
                    
                    print(f"✓ Switched to model: {model_name}")
                    return jsonify({
                        'success': True,
                        'current_model': self.shoplifting_detector.current_model_name,
                        'model_loaded': model_functional
                    })
                else:
                    return jsonify({'success': False, 'error': f'Failed to switch to model {model_name}'}), 400
                    
            except Exception as e:
                print(f"Error switching detection model: {e}")
                import traceback
                traceback.print_exc()
                return jsonify({'success': False, 'error': str(e)}), 500
        
        @self.app.route('/get_settings', methods=['GET'])
        def get_settings():
            """Get general settings"""
            return jsonify({
                'show_new_person_events': self.show_new_person_events
            })
        
        @self.app.route('/update_settings', methods=['POST'])
        def update_settings():
            """Update general settings"""
            try:
                import json as json_lib
                data = json_lib.loads(request.data)
                
                if 'show_new_person_events' in data:
                    self.show_new_person_events = bool(data['show_new_person_events'])
                    print(f"✓ Updated show_new_person_events to {self.show_new_person_events}")
                
                return jsonify({
                    'success': True,
                    'show_new_person_events': self.show_new_person_events
                })
            except Exception as e:
                print(f"Error updating settings: {e}")
                import traceback
                traceback.print_exc()
                return jsonify({'success': False, 'error': str(e)}), 500
        
        @self.app.route('/update_name', methods=['POST'])
        def update_name():
            """Update a person's name"""
            import json as json_lib
            data = json_lib.loads(request.data)
            person_id = data.get('person_id')
            name = data.get('name', '').strip()
            
            if person_id:
                success = self.database.update_person_name(person_id, name if name else None)
                
                # Update name in all notifications for this person
                if success and hasattr(self, 'notifications'):
                    for notif in self.notifications:
                        if notif.get('person_id') == person_id:
                            notif['person_name'] = name if name else f"ID: {person_id}"
                
                # Update name in shoplifting alerts
                if success and hasattr(self, 'shoplifting_alerts'):
                    for alert in self.shoplifting_alerts:
                        if alert.get('person_id') == person_id:
                            alert['person_name'] = name if name else f"ID: {person_id}"
                
                return jsonify({'success': success, 'person_id': person_id, 'name': name})
            return jsonify({'success': False, 'error': 'No person_id provided'})
        
        @self.app.route('/delete_person', methods=['POST'])
        def delete_person():
            """Delete a person from the database"""
            import json as json_lib
            data = json_lib.loads(request.data)
            person_id = data.get('person_id')
            
            if person_id:
                success = self.database.delete_person(person_id)
                
                # Also remove from track_to_person mapping
                if success:
                    tracks_to_remove = [tid for tid, pid in self.track_to_person.items() if pid == person_id]
                    for tid in tracks_to_remove:
                        del self.track_to_person[tid]
                    
                    # Remove from known offenders
                    if hasattr(self, 'known_offenders') and person_id in self.known_offenders:
                        self.known_offenders.remove(person_id)
                    
                    # Remove all notifications for this person
                    if hasattr(self, 'notifications'):
                        self.notifications = [n for n in self.notifications if n.get('person_id') != person_id]
                    
                    # Remove all shoplifting alerts for this person
                    if hasattr(self, 'shoplifting_alerts'):
                        self.shoplifting_alerts = [a for a in self.shoplifting_alerts if a.get('person_id') != person_id]
                    
                    print(f"[DELETE] Removed person {person_id} and all their notifications/alerts")
                
                return jsonify({'success': success, 'person_id': person_id})
            return jsonify({'success': False, 'error': 'No person_id provided'})
        
        @self.app.route('/trigger_manual_event', methods=['POST'])
        def trigger_manual_event():
            """Manually trigger an event (shoplifting, offender, new_person)"""
            import json as json_lib
            import random
            
            try:
                print("[MANUAL EVENT] Received request")
                data = json_lib.loads(request.data)
                print(f"[MANUAL EVENT] Data parsed: {data}")
                
                event_type = data.get('event_type')
                person_id = data.get('person_id')
                print(f"[MANUAL EVENT] event_type={event_type}, person_id={person_id}")
            except Exception as e:
                print(f"[MANUAL EVENT] Error: {e}")
                import traceback
                traceback.print_exc()
                return jsonify({'success': False, 'error': str(e)}), 500
            
            if not event_type:
                return jsonify({'success': False, 'error': 'No event_type provided'})
            
            # If no person_id specified, pick a random person from current tracks or database
            if not person_id:
                # Try to get a random person from current tracks first
                current_persons = [pid for pid in self.track_to_person.values() if not pid.startswith("Track-")]
                
                if current_persons:
                    person_id = random.choice(current_persons)
                    print(f"[MANUAL EVENT] Randomly selected {person_id} from current tracks")
                else:
                    # No one in frame, get from database
                    all_persons = self.database.get_all_persons()
                    if all_persons:
                        person_id = random.choice([p['person_id'] for p in all_persons])
                        print(f"[MANUAL EVENT] Randomly selected {person_id} from database")
                    else:
                        # No persons at all, create a dummy one
                        person_id = self.database.get_next_person_id()
                        self.database.add_person(person_id)
                        print(f"[MANUAL EVENT] Created new dummy person {person_id}")
            
            # Get person name if available
            person_name = self.database.get_person_name(person_id) if hasattr(self.database, 'get_person_name') else None
            
            # Create notification based on event type
            self.notification_id_counter += 1
            
            if event_type == 'shoplifting':
                # Create shoplifting alert
                notification = {
                    'id': f'notif_{self.notification_id_counter}',
                    'type': 'shoplifting',
                    'person_id': person_id,
                    'person_name': person_name,
                    'details': f'Manual shoplifting event for {person_name or person_id}',
                    'timestamp': time.time()
                }
                
                # Also create a shoplifting alert entry
                alert = {
                    'person_id': person_id,
                    'confidence': 0.95,  # High confidence for manual events
                    'timestamp': time.time(),
                    'frame_count': self.frame_count
                }
                self.shoplifting_alerts.append(alert)
                
                # Mark as offender
                self.database.mark_as_offender(person_id, True)
                if person_id not in self.known_offenders:
                    self.known_offenders.add(person_id)
                
                event_name = "Shoplifting Detected"
                
            elif event_type == 'offender':
                notification = {
                    'id': f'notif_{self.notification_id_counter}',
                    'type': 'offender',
                    'person_id': person_id,
                    'person_name': person_name,
                    'details': f'Manual offender alert for {person_name or person_id}',
                    'timestamp': time.time()
                }
                
                # Mark as offender
                self.database.mark_as_offender(person_id, True)
                if person_id not in self.known_offenders:
                    self.known_offenders.add(person_id)
                
                event_name = "Offender Entered"
                
            elif event_type == 'new_person':
                # Only create notification if setting is enabled
                if self.show_new_person_events:
                    notification = {
                        'id': f'notif_{self.notification_id_counter}',
                        'type': 'new_person',
                        'person_id': person_id,
                        'person_name': person_name,
                        'details': f'Manual new person event for {person_name or person_id}',
                        'timestamp': time.time()
                    }
                else:
                    # Still return success, but don't create notification
                    notification = None
                event_name = "New Person Detected"
            else:
                return jsonify({'success': False, 'error': 'Invalid event_type'})
            
            # Add notification (if it exists)
            if notification:
                self.notifications.append(notification)
            if len(self.notifications) > 200:
                self.notifications = self.notifications[-200:]
            
            print(f"[MANUAL EVENT] Created {event_type} event for {person_id}")
            
            return jsonify({
                'success': True,
                'event_type': event_type,
                'event_name': event_name,
                'person_id': person_id,
                'person_name': person_name,
                'notification': notification
            })
        
        @self.app.route('/face_image/<person_id>')
        def face_image(person_id):
            """Get face image for a person"""
            face_img_data = self.database.get_face_image(person_id)
            if face_img_data:
                return Response(face_img_data, mimetype='image/jpeg')
            else:
                # Return a placeholder image with text
                import numpy as np
                placeholder = np.ones((224, 224, 3), dtype=np.uint8) * 40  # Dark gray background
                # Add text "No Image"
                cv2.putText(placeholder, "No Image", (30, 120), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (150, 150, 150), 2)
                _, buffer = cv2.imencode('.jpg', placeholder)
                return Response(buffer.tobytes(), mimetype='image/jpeg')
        
        @self.app.route('/get_tracks', methods=['GET'])
        def get_tracks():
            """Get current tracks with bounding boxes for click detection"""
            tracks_data = []
            with self.frame_lock:
                for track in self.current_tracks:
                    track_id = track.get('track_id')
                    person_id = self.track_to_person.get(track_id)
                    name = None
                    if person_id and not str(person_id).startswith("Track-"):
                        name = self.database.get_person_name(person_id)
                    
                    tracks_data.append({
                        'track_id': track_id,
                        'person_id': person_id,
                        'name': name,
                        'bbox': track.get('bbox')
                    })
            return jsonify({'tracks': tracks_data})
        
        @self.app.route('/get_notifications', methods=['GET'])
        def get_notifications():
            """Get recent notifications with face images"""
            # First, clean up notifications for deleted persons
            if hasattr(self, 'notifications') and hasattr(self.database, 'get_person'):
                valid_notifications = []
                for notif in self.notifications:
                    person_id = notif.get('person_id')
                    # Keep notification if it's not person-related or if person still exists
                    if not person_id or str(person_id).startswith("Track-"):
                        valid_notifications.append(notif)
                    else:
                        # Check if person still exists in database
                        person_exists = self.database.get_person(person_id) is not None
                        if person_exists:
                            valid_notifications.append(notif)
                        else:
                            # Person was deleted, skip this notification
                            pass
                self.notifications = valid_notifications
            
            notifications_with_faces = []
            for notif in self.notifications[-50:]:  # Last 50 notifications
                # Filter out new_person events if setting is disabled
                if notif.get('type') == 'new_person' and not self.show_new_person_events:
                    continue
                
                notif_copy = notif.copy()
                # Add face image URL if person has a real ID
                if notif.get('person_id') and not str(notif.get('person_id')).startswith("Track-"):
                    notif_copy['face_image_url'] = f"/face_image/{notif['person_id']}"
                else:
                    notif_copy['face_image_url'] = None
                notifications_with_faces.append(notif_copy)
            
            # Return last 50 notifications, sorted by timestamp (newest first)
            recent_notifications = sorted(
                notifications_with_faces,
                key=lambda x: x.get('timestamp', 0),
                reverse=True
            )
            return jsonify({
                'notifications': recent_notifications
            })
        
        @self.app.route('/person_details/<person_id>')
        def person_details(person_id):
            """Show person details page"""
            # Get person info from database
            person_name = None
            face_image = None
            if hasattr(self.database, 'get_person_name'):
                person_name = self.database.get_person_name(person_id)
            
            # Get shoplifting incidents for this person
            incidents = [a for a in self.shoplifting_alerts if a.get('person_id') == person_id and a.get('detected')]
            
            # Get evidence for this person (recordings + shoplifting incidents)
            person_evidence = [e for e in self.evidence_files if person_id in e.get('person_ids', [])]
            recordings = [e for e in person_evidence if e.get('type') == 'recording']
            shoplifting_evidence = [e for e in person_evidence if e.get('type') == 'shoplifting']
            
            # Check if known offender
            is_offender = person_id in self.known_offenders
            
            html = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <title>Person Details - Retail Security System</title>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <style>
                    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
                    body {{
                        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
                        background: linear-gradient(135deg, #0a0a0a 0%, #1a1a1a 100%);
                        color: #fff;
                        padding: 0;
                    }}
                    .top-bar {{
                        background: linear-gradient(135deg, #1a1a1a 0%, #2d2d2d 100%);
                        padding: 18px 35px;
                        border-bottom: 2px solid rgba(255, 68, 68, 0.3);
                    }}
                    .container {{ max-width: 1200px; margin: 0 auto; padding: 30px; }}
                    .person-header {{
                        background: rgba(26, 26, 26, 0.8);
                        border-radius: 12px;
                        padding: 30px;
                        margin-bottom: 30px;
                        display: flex;
                        gap: 30px;
                        align-items: center;
                        border: 1px solid rgba(255, 68, 68, 0.3);
                    }}
                    .person-face {{
                        width: 150px;
                        height: 150px;
                        border-radius: 12px;
                        border: 3px solid {'#ff4444' if is_offender else '#4CAF50'};
                        object-fit: cover;
                    }}
                    .person-info h1 {{ font-size: 32px; margin-bottom: 10px; color: {'#ff4444' if is_offender else '#fff'}; }}
                    .person-info p {{ color: #888; margin-bottom: 5px; }}
                    .offender-badge {{
                        display: inline-block;
                        background: #ff4444;
                        color: #fff;
                        padding: 5px 12px;
                        border-radius: 6px;
                        font-size: 12px;
                        font-weight: 600;
                        margin-top: 10px;
                    }}
                    .incidents-section {{
                        background: rgba(26, 26, 26, 0.8);
                        border-radius: 12px;
                        padding: 25px;
                        margin-bottom: 20px;
                    }}
                    .incident-item {{
                        background: rgba(255, 68, 68, 0.1);
                        border-left: 4px solid #ff4444;
                        padding: 15px;
                        margin-bottom: 10px;
                        border-radius: 8px;
                    }}
                </style>
            </head>
            <body>
                <div class="top-bar">
                    <a href="/" style="color: #fff; text-decoration: none; font-weight: 600;">← Back to Live Feed</a>
                </div>
                <div class="container">
                    <div class="person-header">
                        <img src="/face_image/{person_id}" alt="Face" class="person-face" onerror="this.src='data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 width=%27150%27 height=%27150%27%3E%3Crect fill=%27%23333%27 width=%27150%27 height=%27150%27/%3E%3Ctext fill=%27%23888%27 x=%2750%25%27 y=%2750%25%27 text-anchor=%27middle%27 dominant-baseline=%27middle%27%3ENo Image%3C/text%3E%3C/svg%3E'">
                        <div class="person-info">
                            <h1>{person_name or f'Person ID: {person_id}'}</h1>
                            <p>Person ID: {person_id}</p>
                            {f'<div class="offender-badge">KNOWN OFFENDER</div>' if is_offender else ''}
                        </div>
                    </div>
                    <div class="incidents-section">
                        <h2 style="margin-bottom: 20px; color: #ff4444;">Shoplifting Incidents ({len(incidents)})</h2>
            """
            
            if incidents:
                import datetime
                for incident in incidents:
                    timestamp = incident.get('timestamp', time.time())
                    dt = datetime.datetime.fromtimestamp(timestamp)
                    confidence = incident.get('confidence', 0)
                    html += f"""
                    <div class="incident-item">
                        <div style="font-weight: 600; margin-bottom: 5px;">{dt.strftime('%Y-%m-%d %H:%M:%S')}</div>
                        <div style="color: #888; font-size: 14px;">Confidence: {(confidence * 100):.1f}%</div>
                    </div>
                    """
            else:
                html += '<p style="color: #888;">No incidents recorded</p>'
            
            html += """
                    </div>
                </div>
            </body>
            </html>
            """
            return html
        
        @self.app.route('/dashboard_stats', methods=['GET'])
        def dashboard_stats():
            """Get dashboard statistics"""
            # Count unique shoplifting incidents (not all alerts - fixes count going up/down)
            detections = len(self.shoplifting_incidents) if hasattr(self, 'shoplifting_incidents') else 0
            
            # Count offenders (persons with shoplifting incidents)
            offender_ids = set()
            if hasattr(self, 'shoplifting_incidents'):
                for incident in self.shoplifting_incidents:
                    person_id = incident.get('person_id')
                    if person_id:
                        offender_ids.add(person_id)
            offenders = len(offender_ids)
            
            # Count evidence files (incidents + recordings)
            evidence_count = len(self.evidence_files) if hasattr(self, 'evidence_files') else 0
            
            return jsonify({
                'detections': detections,
                'offenders': offenders,
                'evidence': evidence_count
            })
        
        @self.app.route('/toggle_recording', methods=['POST'])
        def toggle_recording():
            """Toggle video recording"""
            import json as json_lib
            data = json_lib.loads(request.data)
            enabled = data.get('enabled', False)
            
            # Store recording state
            if not hasattr(self, 'recording_enabled'):
                self.recording_enabled = False
            
            if enabled and not self.recording_enabled:
                # Start recording
                self._start_recording()
            elif not enabled and self.recording_enabled:
                # Stop recording
                self._stop_recording()
            
            self.recording_enabled = enabled
            
            return jsonify({
                'success': True,
                'recording': self.recording_enabled
            })
        
        @self.app.route('/reset_system', methods=['POST'])
        def reset_system():
            """Reset system - delete all data"""
            try:
                import os
                import shutil
                from pathlib import Path
                
                # Stop any active recording
                if self.recording_enabled:
                    self._stop_recording()
                
                # Clear database - use the database's connection method
                try:
                    conn = self.database._get_connection()
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM face_embeddings")
                    cursor.execute("DELETE FROM persons")
                    conn.commit()
                    print("✓ Database cleared: All persons and embeddings deleted")
                except Exception as db_error:
                    print(f"Error clearing database: {db_error}")
                    import traceback
                    traceback.print_exc()
                
                # Clear evidence files
                evidence_dir = config.DATA_DIR / 'evidence'
                if evidence_dir.exists():
                    shutil.rmtree(evidence_dir)
                evidence_dir.mkdir(exist_ok=True)
                
                # Clear recordings
                recordings_dir = config.DATA_DIR / 'recordings'
                if recordings_dir.exists():
                    shutil.rmtree(recordings_dir)
                recordings_dir.mkdir(exist_ok=True)
                
                # Clear in-memory data
                self.shoplifting_alerts = []
                self.shoplifting_incidents = []
                self.last_shown_incident_id = 0
                self.notifications = []
                self.known_offenders = set()
                self.track_to_person = {}
                self.recordings = []
                self.evidence_files = []
                self.notification_id_counter = 0
                
                # Stop all shoplifting recordings
                if hasattr(self, 'shoplifting_recordings'):
                    for incident_id in list(self.shoplifting_recordings.keys()):
                        self._stop_shoplifting_recording(incident_id)
                    self.shoplifting_recordings = {}
                if hasattr(self, 'shoplifting_recording_buffer'):
                    self.shoplifting_recording_buffer.clear()
                
                print("✓ System reset: All data cleared")
                
                return jsonify({
                    'success': True,
                    'message': 'System reset successfully'
                })
            except Exception as e:
                print(f"Error resetting system: {e}")
                import traceback
                traceback.print_exc()
                return jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/offenders')
        def offenders():
            """View offenders page - Shows people caught shoplifting"""
            # Get all persons who have shoplifting incidents
            offender_ids = set([i.get('person_id') for i in self.shoplifting_incidents if i.get('person_id') and not str(i.get('person_id')).startswith('Track-')])
            
            offenders_data = []
            for person_id in offender_ids:
                person_info = self.database.get_person(person_id) if hasattr(self.database, 'get_person') else None
                if person_info:
                    # Get all incidents for this person
                    person_incidents = [i for i in self.shoplifting_incidents if i.get('person_id') == person_id]
                    latest_incident = person_incidents[-1] if person_incidents else None
                    
                    # Format timestamp
                    import datetime
                    last_seen = "Never"
                    if latest_incident and latest_incident.get('timestamp'):
                        dt = datetime.datetime.fromtimestamp(latest_incident['timestamp'])
                        last_seen = dt.strftime('%Y-%m-%d %H:%M:%S')
                    
                    offenders_data.append({
                        'person_id': person_id,
                        'name': person_info.get('name') or f"Person {person_id}",
                        'last_incident': last_seen,
                        'total_incidents': len(person_incidents),
                        'confidence': latest_incident.get('confidence') if latest_incident else 0.0
                    })
            
            # Sort by last incident time (most recent first)
            offenders_data.sort(key=lambda x: x.get('total_incidents', 0), reverse=True)
            
            html = """
            <!DOCTYPE html>
            <html>
            <head>
                <title>Offenders - Visenty</title>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <style>
                    * { margin: 0; padding: 0; box-sizing: border-box; }
                    body {
                        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Inter', Arial, sans-serif;
                        background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 100%);
                        color: #fff;
                        padding: 0;
                        min-height: 100vh;
                    }
                    .top-bar {
                        background: rgba(15, 15, 26, 0.95);
                        backdrop-filter: blur(20px);
                        padding: 20px 40px;
                        border-bottom: 1px solid rgba(0, 245, 255, 0.2);
                        box-shadow: 0 2px 20px rgba(0, 0, 0, 0.3);
                    }
                    .back-link { 
                        color: #00f5ff;
                        text-decoration: none; 
                        font-weight: 600;
                        font-size: 14px;
                        transition: color 0.2s ease;
                    }
                    .back-link:hover { color: #00c8d4; }
                    .container { max-width: 1400px; margin: 0 auto; padding: 32px; }
                    .page-title { 
                        font-size: 28px; 
                        font-weight: 700; 
                        margin-bottom: 24px; 
                        color: #fff; 
                        letter-spacing: -0.5px;
                    }
                    .offender-card {
                        background: rgba(26, 26, 46, 0.6);
                        backdrop-filter: blur(20px);
                        border-radius: 12px;
                        padding: 20px 24px;
                        margin-bottom: 16px;
                        border-left: 3px solid #FF3B30;
                        border: 1px solid rgba(255, 59, 48, 0.2);
                        transition: all 0.25s ease;
                    }
                    .offender-card:hover {
                        background: rgba(26, 26, 46, 0.8);
                        border-color: rgba(255, 59, 48, 0.4);
                        transform: translateX(4px);
                    }
                    .offender-info { flex: 1; }
                    .offender-name { 
                        font-size: 18px; 
                        font-weight: 600; 
                        color: #FF3B30; 
                        margin-bottom: 8px; 
                    }
                    .offender-details { 
                        color: #8e8e93; 
                        font-size: 13px; 
                        line-height: 1.5;
                    }
                    .empty-state { 
                        text-align: center; 
                        padding: 80px 20px; 
                        color: #8e8e93; 
                    }
                    .empty-state h2 {
                        font-size: 20px;
                        font-weight: 600;
                        margin-bottom: 8px;
                        color: #fff;
                    }
                    .empty-state p {
                        font-size: 14px;
                    }
                </style>
            </head>
            <body>
                <div class="top-bar">
                    <a href="/" class="back-link">← Back to Live Feed</a>
                </div>
                <div class="container">
                    <div class="page-title">Offenders Database</div>
            """
            
            if not offenders_data:
                html += '<div class="empty-state"><h2>No offenders recorded</h2><p>People caught shoplifting will appear here</p></div>'
            else:
                for offender in offenders_data:
                    html += f"""
                    <div class="offender-card">
                        <div style="display: flex; align-items: center; gap: 16px;">
                            <img src="/face_image/{offender['person_id']}?t={int(time.time())}" style="width: 80px; height: 80px; border-radius: 10px; object-fit: cover; border: 2px solid #FF3B30;">
                            <div class="offender-info" style="flex: 1;">
                            <div class="offender-name">{offender['name']}</div>
                            <div class="offender-details">
                                    ID: {offender['person_id']}<br>
                                    Total Incidents: {offender['total_incidents']} | 
                                    Latest Confidence: {(offender['confidence'] * 100):.1f}%<br>
                                    Last Seen: {offender['last_incident']}
                                </div>
                            </div>
                        </div>
                    </div>
                    """
            
            html += """
                </div>
            </body>
            </html>
            """
            return html
        
        @self.app.route('/evidence')
        def evidence():
            """View evidence page - Videos of shoplifting incidents"""
            incident_id = request.args.get('incident', None)
            
            # Get shoplifting evidence (prioritize shoplifting incidents)
            shoplifting_evidence = [e for e in self.evidence_files if e.get('type') == 'shoplifting']
            recording_evidence = [e for e in self.evidence_files if e.get('type') == 'recording']
            
            # Prioritize shoplifting evidence, then recordings
            all_evidence = sorted(shoplifting_evidence + recording_evidence, key=lambda x: x.get('timestamp', 0), reverse=True) if hasattr(self, 'evidence_files') else []
            
            # Show recent shoplifting incidents
            recent_alerts = [a for a in self.shoplifting_alerts if a.get('detected')]
            
            html = """
            <!DOCTYPE html>
            <html>
            <head>
                <title>Evidence - Visenty</title>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <style>
                    * { margin: 0; padding: 0; box-sizing: border-box; }
                    body {
                        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Inter', Arial, sans-serif;
                        background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 100%);
                        color: #fff;
                        padding: 0;
                        min-height: 100vh;
                    }
                    .top-bar {
                        background: rgba(15, 15, 26, 0.95);
                        backdrop-filter: blur(20px);
                        padding: 20px 40px;
                        border-bottom: 1px solid rgba(0, 245, 255, 0.2);
                        box-shadow: 0 2px 20px rgba(0, 0, 0, 0.3);
                    }
                    .back-link {
                        color: #00f5ff;
                        text-decoration: none;
                        font-weight: 600;
                        font-size: 14px;
                        transition: color 0.2s ease;
                    }
                    .back-link:hover { color: #00c8d4; }
                    .container { max-width: 1400px; margin: 0 auto; padding: 32px; }
                    .page-title { 
                        font-size: 28px; 
                        font-weight: 700; 
                        margin-bottom: 24px; 
                        color: #fff;
                        letter-spacing: -0.5px;
                    }
                    .evidence-card {
                        background: rgba(26, 26, 46, 0.6);
                        backdrop-filter: blur(20px);
                        border-radius: 12px;
                        padding: 20px 24px;
                        margin-bottom: 16px;
                        border: 1px solid rgba(0, 245, 255, 0.15);
                        transition: all 0.25s ease;
                    }
                    .evidence-card:hover {
                        background: rgba(26, 26, 46, 0.8);
                        border-color: rgba(0, 245, 255, 0.3);
                    }
                    .evidence-header {
                        display: flex;
                        justify-content: space-between;
                        align-items: center;
                        margin-bottom: 12px;
                    }
                    .evidence-title { 
                        font-size: 16px; 
                        font-weight: 600; 
                        color: #00f5ff; 
                    }
                    .evidence-date { 
                        color: #8e8e93; 
                        font-size: 12px; 
                    }
                    .empty-state { 
                        text-align: center; 
                        padding: 80px 20px; 
                        color: #8e8e93; 
                    }
                    .empty-state h2 {
                        font-size: 20px;
                        font-weight: 600;
                        margin-bottom: 8px;
                        color: #fff;
                    }
                    .empty-state p {
                        font-size: 14px;
                    }
                </style>
            </head>
            <body>
                <div class="top-bar">
                    <a href="/" class="back-link">← Back to Live Feed</a>
                </div>
                <div class="container">
                    <div class="page-title">Evidence Archive <span style="color: #8e8e93; font-size: 16px; font-weight: 400;">(Shoplifting Incidents)</span></div>
            """
            
            # If specific incident requested, highlight it
            if incident_id:
                try:
                    incident_idx = int(incident_id) - 1
                    if 0 <= incident_idx < len(recent_alerts):
                        # Show only this incident
                        alert = recent_alerts[incident_idx]
                        import datetime
                        timestamp = alert.get('timestamp', time.time())
                        dt = datetime.datetime.fromtimestamp(timestamp)
                        person_name = self.database.get_person_name(alert.get('person_id')) if hasattr(self.database, 'get_person_name') else None
                        # Find evidence file for this incident
                        from pathlib import Path
                        from urllib.parse import quote
                        evidence_file = None
                        for ev in self.evidence_files:
                            if ev.get('incident_id') == int(incident_id):
                                evidence_file = ev
                                break
                        
                        video_path = evidence_file.get('path') if evidence_file else None
                        encoded_video_path = quote(str(video_path)) if video_path else None
                        
                        html += f"""
                        <div class="evidence-card" style="border: 2px solid #ff4444; background: rgba(255, 68, 68, 0.1);">
                            <div class="evidence-header">
                                <div class="evidence-title">Shoplifting Incident #{incident_id}</div>
                                <div class="evidence-date">{dt.strftime('%Y-%m-%d %H:%M:%S')}</div>
                            </div>
                            <div style="color: #fff; font-size: 16px; margin: 15px 0;">
                                Person: {person_name or 'Person ID: ' + str(alert.get('person_id'))}
                            </div>
                            <div style="color: #888; font-size: 14px; margin-bottom: 15px;">
                                Confidence: {(alert.get('confidence', 0) * 100):.1f}%
                            </div>
                            {f'''
                            <div style="margin-bottom: 20px;">
                                <h3 style="color: #fff; font-size: 16px; margin-bottom: 10px;">Video Evidence</h3>
                                <video controls style="width: 100%; max-width: 800px; border-radius: 8px; background: #000;">
                                    <source src="/video_file?path={encoded_video_path}" type="video/mp4">
                                    Your browser does not support the video tag.
                                </video>
                            </div>
                            ''' if video_path and Path(video_path).exists() else '''
                            <div style="padding: 15px; background: rgba(255, 68, 68, 0.1); border-radius: 8px; margin-bottom: 15px;">
                                <p style="color: #888; font-size: 14px;">Video recording not available for this incident. Recording may not have been enabled at the time.</p>
                            </div>
                            '''}
                            <div style="margin-top: 15px;">
                                <a href="/person_details/{alert.get('person_id')}" style="color: #ff4444; text-decoration: none; font-weight: 600; margin-right: 15px;">View Person Profile →</a>
                                <a href="/evidence" style="color: #4CAF50; text-decoration: none; font-weight: 600;">← Back to All Evidence</a>
                            </div>
                        </div>
                        """
                    else:
                        html += '<div class="empty-state"><h2>Incident not found</h2></div>'
                except ValueError:
                    html += '<div class="empty-state"><h2>Invalid incident ID</h2></div>'
            elif not all_evidence:
                html += '<div class="empty-state"><h2>No evidence recorded</h2><p>Videos of shoplifting incidents will appear here automatically when detected</p></div>'
            else:
                import datetime
                for evidence in all_evidence[:50]:  # Show last 50
                    timestamp = evidence.get('timestamp', time.time())
                    dt = datetime.datetime.fromtimestamp(timestamp)
                    evidence_type = evidence.get('type', 'unknown')
                    person_ids = evidence.get('person_ids', [])
                    
                    # Get person names
                    person_names = []
                    for pid in person_ids[:3]:  # Show first 3
                        name = self.database.get_person_name(pid) if hasattr(self.database, 'get_person_name') else None
                        person_names.append(name or f"ID: {pid}")
                    
                    if evidence_type == 'recording':
                        meta = evidence.get('metadata', {})
                        filename = evidence.get('path', '').split('/')[-1] if evidence.get('path') else 'Unknown'
                        duration = meta.get('duration', 0)
                        html += f"""
                        <div class="evidence-card" style="border-left: 4px solid #4CAF50;">
                            <div class="evidence-header">
                                <div class="evidence-title">Recording: {filename}</div>
                                <div class="evidence-date">{dt.strftime('%Y-%m-%d %H:%M:%S')}</div>
                            </div>
                            <div style="color: #fff; font-size: 14px; margin: 10px 0;">
                                People involved: {', '.join(person_names)}{'...' if len(person_ids) > 3 else ''}
                            </div>
                            <div style="color: #888; font-size: 12px; margin-bottom: 10px;">
                                Duration: {duration:.1f}s | {len(person_ids)} person(s)
                            </div>
                            <div style="margin-top: 10px;">
                                <a href="/play_recording?path={evidence.get('path', '')}" style="color: #4CAF50; text-decoration: none; font-weight: 600; margin-right: 15px;">▶ Play</a>
                                {f'<a href="/person_details/{person_ids[0]}" style="color: #ff4444; text-decoration: none;">View Person →</a>' if person_ids else ''}
                            </div>
                        </div>
                        """
                    elif evidence_type == 'shoplifting':
                        meta = evidence.get('metadata', {})
                        confidence = meta.get('confidence', 0)
                        incident_id = evidence.get('incident_id')
                        html += f"""
                        <div class="evidence-card" onclick="window.location.href='/evidence?incident={incident_id}'" style="cursor: pointer; border-left: 4px solid #ff4444;">
                            <div class="evidence-header">
                                <div class="evidence-title">Shoplifting Incident #{incident_id or 'N/A'}</div>
                                <div class="evidence-date">{dt.strftime('%Y-%m-%d %H:%M:%S')}</div>
                            </div>
                            <div style="color: #fff; font-size: 14px; margin: 10px 0;">
                                Person: {', '.join(person_names)}
                            </div>
                            <div style="color: #888; font-size: 12px;">
                                Confidence: {(confidence * 100):.1f}%
                            </div>
                            <div style="margin-top: 10px;">
                                <a href="/person_details/{person_ids[0] if person_ids else ''}" style="color: #ff4444; text-decoration: none; font-weight: 600;">View Person Profile →</a>
                            </div>
                        </div>
                        """
            
            html += """
                </div>
            </body>
            </html>
            """
            return html
        
        @self.app.route('/play_recording')
        def play_recording():
            """Play a recording video"""
            from pathlib import Path
            from urllib.parse import quote
            video_path = request.args.get('path', '')
            
            if not video_path:
                return "Video path not provided", 400
            
            video_file = Path(video_path)
            if not video_file.exists():
                return f"Video not found: {video_path}", 404
            
            # URL encode the path for the video source
            encoded_path = quote(str(video_path), safe='')
            
            html = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <title>Play Recording - Retail Security System</title>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <style>
                    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
                    body {{
                        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
                        background: linear-gradient(135deg, #0a0a0a 0%, #1a1a1a 100%);
                        color: #fff;
                        padding: 20px;
                    }}
                    .container {{ max-width: 1400px; margin: 0 auto; }}
                    .top-bar {{
                        background: linear-gradient(135deg, #1a1a1a 0%, #2d2d2d 100%);
                        padding: 18px 35px;
                        border-bottom: 2px solid rgba(255, 68, 68, 0.3);
                        margin-bottom: 20px;
                    }}
                    video {{
                        width: 100%;
                        max-width: 1280px;
                        border-radius: 12px;
                        background: #000;
                    }}
                    .error-message {{
                        color: #ff4444;
                        padding: 20px;
                        background: rgba(255, 68, 68, 0.1);
                        border-radius: 8px;
                        margin-top: 20px;
                    }}
                </style>
            </head>
            <body>
                <div class="top-bar">
                    <a href="/evidence" style="color: #fff; text-decoration: none; font-weight: 600;">← Back to Evidence</a>
                </div>
                <div class="container">
                    <h1 style="margin-bottom: 20px;">Recording Playback</h1>
                    <p style="color: #888; margin-bottom: 15px;">File: {video_file.name}</p>
                    <video controls autoplay style="width: 100%; max-width: 1280px;">
                        <source src="/video_file?path={encoded_path}" type="video/mp4">
                        Your browser does not support the video tag.
                    </video>
                    <div id="errorMsg" class="error-message" style="display: none;"></div>
                </div>
                <script>
                    const video = document.querySelector('video');
                    video.addEventListener('error', function(e) {{
                        console.error('Video error:', e);
                        document.getElementById('errorMsg').style.display = 'block';
                        document.getElementById('errorMsg').textContent = 'Error loading video. Please check if the file exists and is a valid video format.';
                    }});
                    video.addEventListener('loadeddata', function() {{
                        console.log('Video loaded successfully');
                    }});
                </script>
            </body>
            </html>
            """
            return html
        
        @self.app.route('/video_file')
        def video_file():
            """Serve video file with range request support for proper playback"""
            from pathlib import Path
            from flask import send_file, make_response
            from urllib.parse import unquote
            import os
            
            video_path = request.args.get('path', '')
            
            if not video_path:
                return "Video path not provided", 400
            
            # URL decode the path
            video_path = unquote(video_path)
            
            # Convert to Path object for easier handling
            video_file = Path(video_path)
            
            # Check if file exists
            if not video_file.exists():
                print(f"[VIDEO] File not found: {video_path}")
                return f"Video not found: {video_path}", 404
            
            print(f"[VIDEO] Serving video: {video_path}")
            
            # Determine MIME type based on extension
            ext = video_file.suffix.lower()
            mimetype_map = {
                '.mp4': 'video/mp4',
                '.avi': 'video/x-msvideo',
                '.mov': 'video/quicktime',
                '.mkv': 'video/x-matroska',
                '.webm': 'video/webm'
            }
            mimetype = mimetype_map.get(ext, 'video/mp4')
            
            try:
                # Get file size
                file_size = os.path.getsize(video_file)
                
                # Check if range request
                range_header = request.headers.get('Range', None)
                
                if not range_header:
                    # No range request, send full file with Accept-Ranges header
                    print(f"[VIDEO] Sending full file ({file_size} bytes)")
                    with open(video_file, 'rb') as f:
                        data = f.read()
                    
                    response = make_response(data)
                    response.headers['Content-Type'] = mimetype
                    response.headers['Accept-Ranges'] = 'bytes'
                    response.headers['Content-Length'] = str(file_size)
                    response.status_code = 200
                    return response
                
                # Parse range header
                byte_range = range_header.replace('bytes=', '').split('-')
                start = int(byte_range[0]) if byte_range[0] else 0
                end = int(byte_range[1]) if len(byte_range) > 1 and byte_range[1] else file_size - 1
                
                # Ensure end doesn't exceed file size
                end = min(end, file_size - 1)
                length = end - start + 1
                
                print(f"[VIDEO] Range request: {start}-{end}/{file_size} ({length} bytes)")
                
                # Read the requested chunk
                with open(video_file, 'rb') as f:
                    f.seek(start)
                    data = f.read(length)
                
                # Create response with partial content
                response = make_response(data)
                response.headers['Content-Type'] = mimetype
                response.headers['Content-Range'] = f'bytes {start}-{end}/{file_size}'
                response.headers['Accept-Ranges'] = 'bytes'
                response.headers['Content-Length'] = str(length)
                response.status_code = 206  # Partial Content
                
                return response
                
            except Exception as e:
                print(f"[VIDEO] Error serving video file: {e}")
                import traceback
                traceback.print_exc()
                return f"Error serving video: {str(e)}", 500
        
        @self.app.route('/persons')
        def persons():
            """View all registered persons"""
            all_persons = self.database.get_all_persons()
            
            html = """
            <!DOCTYPE html>
            <html>
            <head>
                <title>Registered Persons - Visenty</title>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <style>
                    * { margin: 0; padding: 0; box-sizing: border-box; }
                    body {
                        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Inter', Arial, sans-serif;
                        background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 100%);
                        color: #fff;
                        padding: 0;
                        min-height: 100vh;
                    }
                    .top-bar {
                        background: rgba(15, 15, 26, 0.95);
                        backdrop-filter: blur(20px);
                        padding: 20px 40px;
                        border-bottom: 1px solid rgba(0, 245, 255, 0.2);
                        box-shadow: 0 2px 20px rgba(0, 0, 0, 0.3);
                    }
                    .container { max-width: 1400px; margin: 0 auto; padding: 32px; }
                    h1 { 
                        color: #fff; 
                        font-size: 28px;
                        font-weight: 700;
                        margin-bottom: 24px;
                        letter-spacing: -0.5px;
                    }
                    .back-link { 
                        color: #00f5ff;
                        text-decoration: none; 
                        font-weight: 600;
                        font-size: 14px;
                        transition: color 0.2s ease;
                    }
                    .back-link:hover { color: #00c8d4; }
                    .person-card {
                        background: rgba(26, 26, 46, 0.6);
                        backdrop-filter: blur(20px);
                        border-radius: 12px;
                        padding: 20px 24px;
                        margin-bottom: 16px;
                        border: 1px solid rgba(0, 245, 255, 0.15);
                        transition: all 0.25s ease;
                    }
                    .person-card:hover {
                        background: rgba(26, 26, 46, 0.8);
                        border-color: rgba(0, 245, 255, 0.3);
                    }
                    .person-id { 
                        font-size: 18px; 
                        font-weight: 600; 
                        color: #00f5ff; 
                        margin-bottom: 10px; 
                    }
                    .person-info {
                        display: grid;
                        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                        gap: 15px;
                        margin-top: 10px;
                    }
                    .info-item {
                        display: flex;
                        flex-direction: column;
                    }
                    .info-label {
                        font-size: 12px;
                        color: #888;
                        margin-bottom: 5px;
                    }
                    .info-value {
                        font-size: 16px;
                        color: #fff;
                    }
                    .empty-state {
                        text-align: center;
                        padding: 80px 20px;
                        color: #8e8e93;
                    }
                    .empty-state h2 {
                        font-size: 20px;
                        font-weight: 600;
                        margin-bottom: 8px;
                        color: #fff;
                    }
                    .empty-state p {
                        font-size: 14px;
                    }
                    .stats-bar {
                        background: rgba(26, 26, 46, 0.6);
                        backdrop-filter: blur(20px);
                        padding: 16px 20px;
                        border-radius: 12px;
                        margin-bottom: 20px;
                        display: flex;
                        gap: 30px;
                        border: 1px solid rgba(0, 245, 255, 0.15);
                    }
                    .person-card-content {
                        display: flex;
                        gap: 20px;
                        align-items: flex-start;
                    }
                    .face-image-container {
                        flex-shrink: 0;
                    }
                    .face-image {
                        width: 120px;
                        height: 120px;
                        object-fit: cover;
                        border-radius: 10px;
                        border: 2px solid rgba(0, 245, 255, 0.3);
                        background: rgba(0, 0, 0, 0.3);
                    }
                    .person-details {
                        flex: 1;
                    }
                    .delete-button {
                        background: rgba(255, 59, 48, 0.8);
                        color: #fff;
                        border: 1px solid rgba(255, 59, 48, 0.3);
                        padding: 8px 16px;
                        border-radius: 8px;
                        cursor: pointer;
                        font-size: 13px;
                        font-weight: 600;
                        transition: all 0.2s ease;
                        font-size: 14px;
                        font-weight: bold;
                        margin-top: 10px;
                        transition: background 0.3s;
                    }
                    .delete-button:hover {
                        background: #cc0000;
                    }
                    .delete-button:active {
                        background: #990000;
                    }
                </style>
            </head>
            <body>
                <div class="top-bar">
                    <a href="/" class="back-link">← Back to Live Feed</a>
                </div>
                <div class="container">
                    <h1>Registered Persons</h1>
                    
                    <div class="stats-bar">
                        <div><strong>Total Persons:</strong> <span style="color: #4CAF50;">""" + str(len(all_persons)) + """</span></div>
                        <div><strong>Currently Tracked:</strong> <span style="color: #4CAF50;">""" + str(len([p for p in self.track_to_person.values() if not str(p).startswith("Track-")])) + """</span></div>
                    </div>
            """
            
            if not all_persons:
                html += """
                    <div class="empty-state">
                        <h2>No persons registered yet</h2>
                        <p>Stand in front of the camera to register your face!</p>
                    </div>
                """
            else:
                for person in all_persons:
                    person_id = person['person_id']
                    created_at = person.get('created_at', 'Unknown')
                    last_seen = person.get('last_seen', 'Never')
                    
                    # Get embedding count (thread-safe)
                    try:
                        embeddings = self.database.get_person_embeddings(person_id)
                        embedding_count = len(embeddings) if embeddings else 0
                    except Exception as e:
                        print(f"Error getting embeddings for person {person_id}: {e}")
                        embedding_count = 0
                    
                    name = person.get('name') or f"ID: {person_id}"
                    has_face_image = person.get('face_image') is not None
                    html += f"""
                    <div class="person-card">
                        <div class="person-card-content">
                            <div class="face-image-container">
                                <img src="/face_image/{person_id}?t={int(time.time())}" alt="Face" class="face-image">
                            </div>
                            <div class="person-details">
                                <div class="person-id">{name}</div>
                                <div style="font-size: 12px; color: #888; margin-bottom: 10px;">Person ID: {person_id}</div>
                                <div class="person-info">
                                    <div class="info-item">
                                        <span class="info-label">Face Embeddings</span>
                                        <span class="info-value">{embedding_count}</span>
                                    </div>
                                    <div class="info-item">
                                        <span class="info-label">Created</span>
                                        <span class="info-value">{created_at}</span>
                                    </div>
                                    <div class="info-item">
                                        <span class="info-label">Last Seen</span>
                                        <span class="info-value">{last_seen}</span>
                                    </div>
                                </div>
                                <button class="delete-button" onclick="deletePerson('{person_id}', '{name}')">
                                    Delete Person
                                </button>
                            </div>
                        </div>
                    </div>
                    """
            
            html += """
                </div>
                
                <script>
                    function deletePerson(personId, personName) {
                        fetch('/delete_person', {
                            method: 'POST',
                            headers: {'Content-Type': 'application/json'},
                            body: JSON.stringify({person_id: personId})
                        })
                        .then(r => r.json())
                        .then(data => {
                            if (data.success) {
                                location.reload();
                            } else {
                                alert('Failed to delete person: ' + (data.error || 'Unknown error'));
                            }
                        })
                        .catch(err => {
                            console.error('Error deleting person:', err);
                            alert('Error deleting person');
                        });
                    }
                </script>
            </body>
            </html>
            """
            
            return html
        
        @self.app.route('/store')
        def store():
            """Store management page"""
            import qrcode
            from io import BytesIO
            import os
            
            # Get or create store
            store_data = self.store_database.get_first_store()
            if not store_data:
                # Create default store
                store_id = self.store_database.create_store("My Store")
                store_data = self.store_database.get_store(store_id)
            
            # Get cameras
            cameras = self.store_database.get_cameras(store_data['id'])
            
            # Build cameras HTML
            cameras_html = ""
            for cam in cameras:
                status_badge = "✓ Active" if cam['is_active'] else "✗ Inactive"
                status_color = "#34C759" if cam['is_active'] else "#8e8e93"
                orientation_text = f"{cam['orientation']}°"
                
                # Determine camera source display
                if cam.get('camera_url'):
                    source_label = "Camera URL"
                    source_value = cam['camera_url'][:50] + ('...' if len(cam['camera_url']) > 50 else '')
                    source_type = "IP/Phone Camera"
                else:
                    source_label = "Camera Index"
                    source_value = str(cam['camera_index'])
                    source_type = "Device Camera"
                
                cameras_html += f'''
                    <div class="person-card">
                        <div class="person-card-content" style="display: flex; gap: 20px; align-items: flex-start;">
                            <div class="person-details" style="flex: 1;">
                                <div class="person-id">{cam['name']}</div>
                                <div style="font-size: 12px; color: #8e8e93; margin-bottom: 10px;">{source_type}</div>
                                <div class="person-info">
                                    <div class="info-item">
                                        <div class="info-label">{source_label}</div>
                                        <div class="info-value" style="font-family: monospace; font-size: 12px;">{source_value}</div>
                                    </div>
                                    <div class="info-item">
                                        <div class="info-label">Orientation</div>
                                        <div class="info-value">{orientation_text}</div>
                                    </div>
                                    <div class="info-item">
                                        <div class="info-label">Status</div>
                                        <div class="info-value" style="color: {status_color};">{status_badge}</div>
                                    </div>
                                    <div class="info-item">
                                        <div class="info-label">Created</div>
                                        <div class="info-value">{cam['created_at']}</div>
                                    </div>
                                </div>
                                <div style="margin-top: 12px; display: flex; gap: 10px;">
                                    <button onclick="updateCameraOrientation({cam['id']}, {cam['orientation']})" class="btn-secondary" style="font-size: 13px; padding: 6px 14px;">
                                        Rotate
                                    </button>
                                    <button onclick="toggleCameraStatus({cam['id']})" class="btn-secondary" style="font-size: 13px; padding: 6px 14px;">
                                        {('Deactivate' if cam['is_active'] else 'Activate')}
                                    </button>
                                    <button onclick="deleteCamera({cam['id']})" class="delete-button" style="font-size: 13px; padding: 6px 14px;">Delete</button>
                                </div>
                            </div>
                        </div>
                    </div>
                '''
            
            if not cameras_html:
                cameras_html = '''
                    <div class="empty-state">
                        <h2>No Cameras Configured</h2>
                        <p>Add cameras to manage multiple video sources and their orientations</p>
                    </div>
                '''
            
            # Get authorized persons
            authorized_persons = self.store_database.get_authorized_persons(store_data['id'])
            
            # Build authorized persons HTML
            persons_html = ""
            for person in authorized_persons:
                status_badge = "✓ Active" if person['is_active'] else "✗ Inactive"
                status_color = "#34C759" if person['is_active'] else "#8e8e93"
                qr_display = ""
                
                if person['qr_code_path']:
                    qr_url = f"/store_qr/{person['id']}"
                    qr_display = f'''
                        <div class="qr-code-display">
                            <img src="{qr_url}" alt="QR Code" style="width: 150px; height: 150px; border-radius: 8px; border: 2px solid rgba(0, 245, 255, 0.3);">
                            <a href="{qr_url}" download="qr_code_{person['name'].replace(' ', '_')}.png" class="btn-secondary" style="margin-top: 8px; font-size: 12px; padding: 6px 12px;">Download QR</a>
                        </div>
                    '''
                
                persons_html += f'''
                    <div class="person-card">
                        <div class="person-card-content" style="display: flex; gap: 20px; align-items: flex-start;">
                            <div class="person-details" style="flex: 1;">
                                <div class="person-id">{person['name']}</div>
                                <div class="person-info">
                                    <div class="info-item">
                                        <div class="info-label">Email</div>
                                        <div class="info-value">{person['email'] or 'N/A'}</div>
                                    </div>
                                    <div class="info-item">
                                        <div class="info-label">Role</div>
                                        <div class="info-value">{person['role'] or 'N/A'}</div>
                                    </div>
                                    <div class="info-item">
                                        <div class="info-label">Status</div>
                                        <div class="info-value" style="color: {status_color};">{status_badge}</div>
                                    </div>
                                    <div class="info-item">
                                        <div class="info-label">Created</div>
                                        <div class="info-value">{person['created_at']}</div>
                                    </div>
                                    <div class="info-item">
                                        <div class="info-label">Access Key</div>
                                        <div class="info-value" style="font-family: monospace; font-size: 11px; word-break: break-all;">{person['access_key'][:20]}...</div>
                                    </div>
                                </div>
                                <div style="margin-top: 12px; display: flex; gap: 10px;">
                                    <button onclick="togglePersonStatus({person['id']})" class="btn-secondary" style="font-size: 13px; padding: 6px 14px;">
                                        {('Deactivate' if person['is_active'] else 'Activate')}
                                    </button>
                                    <button onclick="deletePerson({person['id']})" class="delete-button" style="font-size: 13px; padding: 6px 14px;">Delete</button>
                                    <button onclick="copyAccessKey('{person['access_key']}')" class="btn-secondary" style="font-size: 13px; padding: 6px 14px;">Copy Key</button>
                                </div>
                            </div>
                            {qr_display}
                        </div>
                    </div>
                '''
            
            if not persons_html:
                persons_html = '''
                    <div class="empty-state">
                        <h2>No Authorized Personnel</h2>
                        <p>Add people to grant them access to the system data</p>
                    </div>
                '''
            
            html = f'''
            <!DOCTYPE html>
            <html>
            <head>
                <title>Store Management - Visenty</title>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <style>
                    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
                    body {{
                        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Inter', Arial, sans-serif;
                        background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 100%);
                        color: #fff;
                        padding: 0;
                        min-height: 100vh;
                    }}
                    .top-bar {{
                        background: rgba(15, 15, 26, 0.95);
                        backdrop-filter: blur(20px);
                        padding: 20px 40px;
                        border-bottom: 1px solid rgba(0, 245, 255, 0.2);
                        box-shadow: 0 2px 20px rgba(0, 0, 0, 0.3);
                    }}
                    .container {{ max-width: 1400px; margin: 0 auto; padding: 32px; }}
                    h1 {{ 
                        color: #fff; 
                        font-size: 28px;
                        font-weight: 700;
                        margin-bottom: 24px;
                        letter-spacing: -0.5px;
                    }}
                    h2 {{
                        color: #fff;
                        font-size: 22px;
                        font-weight: 600;
                        margin: 32px 0 16px 0;
                    }}
                    .back-link {{ 
                        color: #00f5ff;
                        text-decoration: none; 
                        font-weight: 600;
                        font-size: 14px;
                        transition: color 0.2s ease;
                    }}
                    .back-link:hover {{ color: #00c8d4; }}
                    .store-info-card {{
                        background: rgba(26, 26, 46, 0.6);
                        backdrop-filter: blur(20px);
                        border-radius: 12px;
                        padding: 24px;
                        margin-bottom: 24px;
                        border: 1px solid rgba(0, 245, 255, 0.15);
                    }}
                    .form-group {{
                        margin-bottom: 20px;
                    }}
                    .form-label {{
                        display: block;
                        font-size: 14px;
                        font-weight: 600;
                        color: #fff;
                        margin-bottom: 8px;
                    }}
                    .form-input {{
                        width: 100%;
                        padding: 12px 16px;
                        background: rgba(255, 255, 255, 0.05);
                        border: 1px solid rgba(255, 255, 255, 0.1);
                        border-radius: 8px;
                        color: #fff;
                        font-size: 14px;
                        transition: all 0.2s ease;
                    }}
                    .form-input:focus {{
                        outline: none;
                        background: rgba(255, 255, 255, 0.08);
                        border-color: #00f5ff;
                    }}
                    .btn-primary {{
                        background: #00f5ff;
                        color: #fff;
                        padding: 12px 24px;
                        border: none;
                        border-radius: 8px;
                        cursor: pointer;
                        font-size: 14px;
                        font-weight: 600;
                        transition: all 0.25s ease;
                    }}
                    .btn-primary:hover {{
                        background: #00c8d4;
                        transform: translateY(-1px);
                        box-shadow: 0 4px 16px rgba(0, 245, 255, 0.4);
                    }}
                    .btn-secondary {{
                        background: rgba(255, 255, 255, 0.08);
                        color: #fff;
                        padding: 12px 24px;
                        border: 1px solid rgba(255, 255, 255, 0.15);
                        border-radius: 8px;
                        cursor: pointer;
                        font-size: 14px;
                        font-weight: 600;
                        transition: all 0.2s ease;
                        display: inline-block;
                        text-decoration: none;
                    }}
                    .btn-secondary:hover {{
                        background: rgba(255, 255, 255, 0.12);
                    }}
                    .person-card {{
                        background: rgba(26, 26, 46, 0.6);
                        backdrop-filter: blur(20px);
                        border-radius: 12px;
                        padding: 20px 24px;
                        margin-bottom: 16px;
                        border: 1px solid rgba(0, 245, 255, 0.15);
                        transition: all 0.25s ease;
                    }}
                    .person-card:hover {{
                        background: rgba(26, 26, 46, 0.8);
                        border-color: rgba(0, 245, 255, 0.3);
                    }}
                    .person-id {{ 
                        font-size: 18px; 
                        font-weight: 600; 
                        color: #00f5ff; 
                        margin-bottom: 10px; 
                    }}
                    .person-info {{
                        display: grid;
                        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                        gap: 15px;
                        margin-top: 10px;
                    }}
                    .info-item {{
                        display: flex;
                        flex-direction: column;
                    }}
                    .info-label {{
                        font-size: 12px;
                        color: #888;
                        margin-bottom: 5px;
                    }}
                    .info-value {{
                        font-size: 16px;
                        color: #fff;
                    }}
                    .empty-state {{
                        text-align: center;
                        padding: 80px 20px;
                        color: #8e8e93;
                    }}
                    .empty-state h2 {{
                        font-size: 20px;
                        font-weight: 600;
                        margin-bottom: 8px;
                        color: #fff;
                    }}
                    .empty-state p {{
                        font-size: 14px;
                    }}
                    .delete-button {{
                        background: rgba(255, 59, 48, 0.8);
                        color: #fff;
                        border: 1px solid rgba(255, 59, 48, 0.3);
                        padding: 8px 16px;
                        border-radius: 8px;
                        cursor: pointer;
                        font-size: 13px;
                        font-weight: 600;
                        transition: all 0.2s ease;
                    }}
                    .delete-button:hover {{
                        background: #cc0000;
                    }}
                    .grid-2 {{
                        display: grid;
                        grid-template-columns: 1fr 1fr;
                        gap: 16px;
                    }}
                    @media (max-width: 768px) {{
                        .grid-2 {{ grid-template-columns: 1fr; }}
                    }}
                    .modal {{
                        display: none;
                        position: fixed;
                        top: 0;
                        left: 0;
                        width: 100%;
                        height: 100%;
                        background: rgba(0, 0, 0, 0.8);
                        z-index: 1000;
                        align-items: center;
                        justify-content: center;
                    }}
                    .modal.active {{
                        display: flex;
                    }}
                    .modal-content {{
                        background: rgba(26, 26, 46, 0.95);
                        backdrop-filter: blur(20px);
                        padding: 32px;
                        border-radius: 16px;
                        max-width: 500px;
                        width: 90%;
                        border: 1px solid rgba(0, 245, 255, 0.2);
                        box-shadow: 0 8px 40px rgba(0, 0, 0, 0.5);
                    }}
                    .modal-header {{
                        display: flex;
                        justify-content: space-between;
                        align-items: center;
                        margin-bottom: 24px;
                    }}
                    .modal-title {{
                        font-size: 22px;
                        font-weight: 700;
                        color: #fff;
                    }}
                    .close-btn {{
                        background: none;
                        border: none;
                        color: #8e8e93;
                        font-size: 28px;
                        cursor: pointer;
                        padding: 0;
                        width: 32px;
                        height: 32px;
                        line-height: 1;
                    }}
                    .close-btn:hover {{
                        color: #fff;
                    }}
                    .qr-code-display {{
                        display: flex;
                        flex-direction: column;
                        align-items: center;
                        gap: 8px;
                    }}
                </style>
            </head>
            <body>
                <div class="top-bar">
                    <a href="/" class="back-link">← Back to Dashboard</a>
                </div>
                
                <div class="container">
                    <h1>🏪 Store Management</h1>
                    
                    <!-- Store Information -->
                    <div class="store-info-card">
                        <h2 style="margin-top: 0;">Store Information</h2>
                        <form id="storeForm">
                            <div class="grid-2">
                                <div class="form-group">
                                    <label class="form-label">Store Name</label>
                                    <input type="text" class="form-input" id="storeName" value="{store_data['name']}" placeholder="Enter store name">
                                </div>
                                <div class="form-group">
                                    <label class="form-label">Phone</label>
                                    <input type="text" class="form-input" id="storePhone" value="{store_data['phone'] or ''}" placeholder="Enter phone number">
                                </div>
                            </div>
                            <div class="grid-2">
                                <div class="form-group">
                                    <label class="form-label">Email</label>
                                    <input type="email" class="form-input" id="storeEmail" value="{store_data['email'] or ''}" placeholder="Enter email">
                                </div>
                                <div class="form-group">
                                    <label class="form-label">Logo Path</label>
                                    <input type="text" class="form-input" id="storeLogo" value="{store_data['logo_path'] or ''}" placeholder="Enter logo path or URL">
                                </div>
                            </div>
                            <div class="form-group">
                                <label class="form-label">Address</label>
                                <input type="text" class="form-input" id="storeAddress" value="{store_data['address'] or ''}" placeholder="Enter store address">
                            </div>
                            <button type="submit" class="btn-primary">Save Store Information</button>
                        </form>
                    </div>
                    
                    <!-- Camera Management -->
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; margin-top: 32px;">
                        <h2 style="margin: 0;">📹 Camera Configuration</h2>
                        <div style="display: flex; gap: 12px;">
                            <a href="/live_camera_layout" class="btn-primary" style="text-decoration: none; display: inline-flex; align-items: center; gap: 8px;">
                                <span>🎬</span> Live Camera Layout
                            </a>
                            <button onclick="openAddCameraModal()" class="btn-primary">+ Add Camera</button>
                        </div>
                    </div>
                    
                    <div id="camerasList">
                        {cameras_html}
                    </div>
                    
                    <!-- Authorized Personnel -->
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; margin-top: 32px;">
                        <h2 style="margin: 0;">Authorized Personnel</h2>
                        <button onclick="openAddPersonModal()" class="btn-primary">+ Add Person</button>
                    </div>
                    
                    <div id="personsList">
                        {persons_html}
                    </div>
                </div>
                
                <!-- Add Camera Modal -->
                <div id="addCameraModal" class="modal">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h3 class="modal-title">Add Camera</h3>
                            <button class="close-btn" onclick="closeAddCameraModal()">&times;</button>
                        </div>
                        <form id="addCameraForm">
                            <div class="form-group">
                                <label class="form-label">Camera Name *</label>
                                <input type="text" class="form-input" id="cameraName" placeholder="e.g., Front Entrance, Checkout Area" required>
                            </div>
                            <div class="form-group">
                                <label class="form-label">Camera Type *</label>
                                <select class="form-input" id="cameraType" onchange="toggleCameraInput()">
                                    <option value="device">Device Camera (USB/Built-in)</option>
                                    <option value="url">IP Camera / Phone Camera (URL)</option>
                                </select>
                            </div>
                            <div class="form-group" id="cameraIndexGroup">
                                <label class="form-label">Camera Index *</label>
                                <input type="number" class="form-input" id="cameraIndex" placeholder="0, 1, 2, 3..." min="0" max="10">
                                <small style="color: #8e8e93; font-size: 12px; margin-top: 4px; display: block;">Hardware camera index (0 = first camera, 1 = second, etc.)</small>
                            </div>
                            <div class="form-group" id="cameraUrlGroup" style="display: none;">
                                <label class="form-label">Camera URL *</label>
                                <input type="text" class="form-input" id="cameraUrl" placeholder="e.g., http://192.168.1.100:8080/video or rtsp://...">
                                <small style="color: #8e8e93; font-size: 12px; margin-top: 4px; display: block;">
                                    For phone cameras, use apps like IP Webcam (Android) or EpocCam (iOS)<br>
                                    Example: http://192.168.1.100:8080/video
                                </small>
                            </div>
                            <div class="form-group">
                                <label class="form-label">Orientation</label>
                                <select class="form-input" id="cameraOrientation">
                                    <option value="0">0° (Normal)</option>
                                    <option value="90">90° (Clockwise)</option>
                                    <option value="180">180° (Upside Down)</option>
                                    <option value="270">270° (Counter-clockwise)</option>
                                </select>
                            </div>
                            <button type="submit" class="btn-primary" style="width: 100%;">Add Camera</button>
                        </form>
                    </div>
                </div>
                
                <!-- Add Person Modal -->
                <div id="addPersonModal" class="modal">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h3 class="modal-title">Add Authorized Person</h3>
                            <button class="close-btn" onclick="closeAddPersonModal()">&times;</button>
                        </div>
                        <form id="addPersonForm">
                            <div class="form-group">
                                <label class="form-label">Name *</label>
                                <input type="text" class="form-input" id="personName" placeholder="Enter name" required>
                            </div>
                            <div class="form-group">
                                <label class="form-label">Email</label>
                                <input type="email" class="form-input" id="personEmail" placeholder="Enter email">
                            </div>
                            <div class="form-group">
                                <label class="form-label">Role</label>
                                <input type="text" class="form-input" id="personRole" placeholder="e.g., Manager, Staff, Owner">
                            </div>
                            <button type="submit" class="btn-primary" style="width: 100%;">Add Person & Generate QR Code</button>
                        </form>
                    </div>
                </div>
                
                <script>
                    // Store form submission
                    document.getElementById('storeForm').addEventListener('submit', async (e) => {{
                        e.preventDefault();
                        
                        const data = {{
                            name: document.getElementById('storeName').value,
                            phone: document.getElementById('storePhone').value,
                            email: document.getElementById('storeEmail').value,
                            logo_path: document.getElementById('storeLogo').value,
                            address: document.getElementById('storeAddress').value
                        }};
                        
                        try {{
                            const response = await fetch('/api/store/update', {{
                                method: 'POST',
                                headers: {{ 'Content-Type': 'application/json' }},
                                body: JSON.stringify(data)
                            }});
                            
                            const result = await response.json();
                            if (result.success) {{
                                alert('Store information updated successfully!');
                            }} else {{
                                alert('Failed to update store: ' + (result.error || 'Unknown error'));
                            }}
                        }} catch (err) {{
                            console.error('Error updating store:', err);
                            alert('Error updating store information');
                        }}
                    }});
                    
                    // Add person modal
                    function openAddPersonModal() {{
                        document.getElementById('addPersonModal').classList.add('active');
                    }}
                    
                    function closeAddPersonModal() {{
                        document.getElementById('addPersonModal').classList.remove('active');
                        document.getElementById('addPersonForm').reset();
                    }}
                    
                    // Add person form submission
                    document.getElementById('addPersonForm').addEventListener('submit', async (e) => {{
                        e.preventDefault();
                        
                        const data = {{
                            name: document.getElementById('personName').value,
                            email: document.getElementById('personEmail').value,
                            role: document.getElementById('personRole').value
                        }};
                        
                        try {{
                            const response = await fetch('/api/store/add_person', {{
                                method: 'POST',
                                headers: {{ 'Content-Type': 'application/json' }},
                                body: JSON.stringify(data)
                            }});
                            
                            const result = await response.json();
                            if (result.success) {{
                                alert('Person added successfully!\\nAccess Key: ' + result.access_key);
                                closeAddPersonModal();
                                location.reload();
                            }} else {{
                                alert('Failed to add person: ' + (result.error || 'Unknown error'));
                            }}
                        }} catch (err) {{
                            console.error('Error adding person:', err);
                            alert('Error adding person');
                        }}
                    }});
                    
                    // Toggle person status
                    async function togglePersonStatus(personId) {{
                        try {{
                            const response = await fetch('/api/store/toggle_person', {{
                                method: 'POST',
                                headers: {{ 'Content-Type': 'application/json' }},
                                body: JSON.stringify({{ person_id: personId }})
                            }});
                            
                            const result = await response.json();
                            if (result.success) {{
                                location.reload();
                            }} else {{
                                alert('Failed to toggle status: ' + (result.error || 'Unknown error'));
                            }}
                        }} catch (err) {{
                            console.error('Error toggling status:', err);
                            alert('Error toggling person status');
                        }}
                    }}
                    
                    // Delete person
                    async function deletePerson(personId) {{
                        if (!confirm('Are you sure you want to delete this person? This will revoke their access.')) {{
                            return;
                        }}
                        
                        try {{
                            const response = await fetch('/api/store/delete_person', {{
                                method: 'POST',
                                headers: {{ 'Content-Type': 'application/json' }},
                                body: JSON.stringify({{ person_id: personId }})
                            }});
                            
                            const result = await response.json();
                            if (result.success) {{
                                location.reload();
                            }} else {{
                                alert('Failed to delete person: ' + (result.error || 'Unknown error'));
                            }}
                        }} catch (err) {{
                            console.error('Error deleting person:', err);
                            alert('Error deleting person');
                        }}
                    }}
                    
                    // Copy access key
                    function copyAccessKey(key) {{
                        navigator.clipboard.writeText(key).then(() => {{
                            alert('Access key copied to clipboard!');
                        }}).catch(err => {{
                            console.error('Error copying key:', err);
                            alert('Failed to copy access key');
                        }});
                    }}
                    
                    // Close modal when clicking outside
                    document.getElementById('addPersonModal').addEventListener('click', (e) => {{
                        if (e.target.id === 'addPersonModal') {{
                            closeAddPersonModal();
                        }}
                    }});
                    
                    // Camera management functions
                    function openAddCameraModal() {{
                        document.getElementById('addCameraModal').classList.add('active');
                    }}
                    
                    function closeAddCameraModal() {{
                        document.getElementById('addCameraModal').classList.remove('active');
                        document.getElementById('addCameraForm').reset();
                        toggleCameraInput(); // Reset to device camera view
                    }}
                    
                    function toggleCameraInput() {{
                        const type = document.getElementById('cameraType').value;
                        const indexGroup = document.getElementById('cameraIndexGroup');
                        const urlGroup = document.getElementById('cameraUrlGroup');
                        const indexInput = document.getElementById('cameraIndex');
                        const urlInput = document.getElementById('cameraUrl');
                        
                        if (type === 'device') {{
                            indexGroup.style.display = 'block';
                            urlGroup.style.display = 'none';
                            indexInput.required = true;
                            urlInput.required = false;
                        }} else {{
                            indexGroup.style.display = 'none';
                            urlGroup.style.display = 'block';
                            indexInput.required = false;
                            urlInput.required = true;
                        }}
                    }}
                    
                    document.getElementById('addCameraForm').addEventListener('submit', async (e) => {{
                        e.preventDefault();
                        
                        const type = document.getElementById('cameraType').value;
                        const data = {{
                            name: document.getElementById('cameraName').value,
                            orientation: parseInt(document.getElementById('cameraOrientation').value)
                        }};
                        
                        if (type === 'device') {{
                            data.camera_index = parseInt(document.getElementById('cameraIndex').value);
                        }} else {{
                            data.camera_url = document.getElementById('cameraUrl').value;
                        }}
                        
                        try {{
                            const response = await fetch('/api/store/add_camera', {{
                                method: 'POST',
                                headers: {{ 'Content-Type': 'application/json' }},
                                body: JSON.stringify(data)
                            }});
                            
                            const result = await response.json();
                            if (result.success) {{
                                alert('Camera added successfully!');
                                closeAddCameraModal();
                                location.reload();
                            }} else {{
                                alert('Failed to add camera: ' + (result.error || 'Unknown error'));
                            }}
                        }} catch (err) {{
                            console.error('Error adding camera:', err);
                            alert('Error adding camera');
                        }}
                    }});
                    
                    async function updateCameraOrientation(cameraId, currentOrientation) {{
                        const newOrientation = (currentOrientation + 90) % 360;
                        
                        try {{
                            const response = await fetch('/api/store/update_camera', {{
                                method: 'POST',
                                headers: {{ 'Content-Type': 'application/json' }},
                                body: JSON.stringify({{ 
                                    camera_id: cameraId, 
                                    orientation: newOrientation 
                                }})
                            }});
                            
                            const result = await response.json();
                            if (result.success) {{
                                location.reload();
                            }} else {{
                                alert('Failed to update orientation: ' + (result.error || 'Unknown error'));
                            }}
                        }} catch (err) {{
                            console.error('Error updating orientation:', err);
                            alert('Error updating camera orientation');
                        }}
                    }}
                    
                    async function toggleCameraStatus(cameraId) {{
                        try {{
                            const response = await fetch('/api/store/toggle_camera', {{
                                method: 'POST',
                                headers: {{ 'Content-Type': 'application/json' }},
                                body: JSON.stringify({{ camera_id: cameraId }})
                            }});
                            
                            const result = await response.json();
                            if (result.success) {{
                                location.reload();
                            }} else {{
                                alert('Failed to toggle status: ' + (result.error || 'Unknown error'));
                            }}
                        }} catch (err) {{
                            console.error('Error toggling status:', err);
                            alert('Error toggling camera status');
                        }}
                    }}
                    
                    async function deleteCamera(cameraId) {{
                        if (!confirm('Are you sure you want to delete this camera?')) {{
                            return;
                        }}
                        
                        try {{
                            const response = await fetch('/api/store/delete_camera', {{
                                method: 'POST',
                                headers: {{ 'Content-Type': 'application/json' }},
                                body: JSON.stringify({{ camera_id: cameraId }})
                            }});
                            
                            const result = await response.json();
                            if (result.success) {{
                                location.reload();
                            }} else {{
                                alert('Failed to delete camera: ' + (result.error || 'Unknown error'));
                            }}
                        }} catch (err) {{
                            console.error('Error deleting camera:', err);
                            alert('Error deleting camera');
                        }}
                    }}
                    
                    // Close camera modal when clicking outside
                    document.getElementById('addCameraModal').addEventListener('click', (e) => {{
                        if (e.target.id === 'addCameraModal') {{
                            closeAddCameraModal();
                        }}
                    }});
                </script>
            </body>
            </html>
            '''
            
            return html
        
        @self.app.route('/camera_layout')
        def camera_layout():
            """Camera Layout Manager - Visual tile-based layout editor"""
            store_data = self.store_database.get_first_store()
            if not store_data:
                store_id = self.store_database.create_store("My Store")
                store_data = self.store_database.get_store(store_id)
            
            cameras = self.store_database.get_cameras(store_data['id'])
            
            # Build cameras JSON for JavaScript
            import json
            cameras_json = json.dumps(cameras)
            
            html = f'''
            <!DOCTYPE html>
            <html>
            <head>
                <title>Camera Layout Manager - Visenty</title>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <style>
                    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
                    body {{
                        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Inter', Arial, sans-serif;
                        background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 100%);
                        color: #fff;
                        padding: 0;
                        min-height: 100vh;
                    }}
                    .top-bar {{
                        background: rgba(15, 15, 26, 0.95);
                        backdrop-filter: blur(20px);
                        padding: 20px 40px;
                        border-bottom: 1px solid rgba(0, 245, 255, 0.2);
                        box-shadow: 0 2px 20px rgba(0, 0, 0, 0.3);
                        display: flex;
                        justify-content: space-between;
                        align-items: center;
                    }}
                    .back-link {{ 
                        color: #00f5ff;
                        text-decoration: none; 
                        font-weight: 600;
                        font-size: 14px;
                        transition: color 0.2s ease;
                    }}
                    .back-link:hover {{ color: #00c8d4; }}
                    .container {{ max-width: 1600px; margin: 0 auto; padding: 32px; }}
                    h1 {{ 
                        color: #fff; 
                        font-size: 28px;
                        font-weight: 700;
                        margin-bottom: 16px;
                        letter-spacing: -0.5px;
                    }}
                    .layout-controls {{
                        display: flex;
                        gap: 16px;
                        margin-bottom: 24px;
                        flex-wrap: wrap;
                        align-items: center;
                    }}
                    .preset-btn {{
                        padding: 12px 24px;
                        background: rgba(0, 245, 255, 0.1);
                        color: #00f5ff;
                        border: 1px solid rgba(0, 245, 255, 0.3);
                        border-radius: 8px;
                        cursor: pointer;
                        font-size: 14px;
                        font-weight: 600;
                        transition: all 0.2s ease;
                    }}
                    .preset-btn:hover {{
                        background: rgba(0, 245, 255, 0.2);
                        border-color: #00f5ff;
                        transform: translateY(-1px);
                    }}
                    .preset-btn.active {{
                        background: #00f5ff;
                        color: #0f0f1a;
                        border-color: #00f5ff;
                    }}
                    .layout-grid {{
                        position: relative;
                        background: rgba(26, 26, 46, 0.6);
                        backdrop-filter: blur(20px);
                        border-radius: 16px;
                        border: 2px solid rgba(0, 245, 255, 0.2);
                        padding: 20px;
                        display: grid;
                        grid-template-columns: repeat(4, 1fr);
                        grid-template-rows: repeat(4, 1fr);
                        gap: 12px;
                        height: 600px;
                        margin-bottom: 24px;
                    }}
                    .camera-tile {{
                        background: linear-gradient(135deg, rgba(0, 245, 255, 0.15) 0%, rgba(0, 200, 212, 0.15) 100%);
                        border: 2px solid rgba(0, 245, 255, 0.4);
                        border-radius: 12px;
                        padding: 16px;
                        cursor: move;
                        transition: all 0.2s ease;
                        position: relative;
                        overflow: hidden;
                        display: flex;
                        flex-direction: column;
                        align-items: center;
                        justify-content: center;
                    }}
                    .camera-tile:hover {{
                        background: linear-gradient(135deg, rgba(0, 245, 255, 0.25) 0%, rgba(0, 200, 212, 0.25) 100%);
                        border-color: #00f5ff;
                        transform: translateY(-2px);
                        box-shadow: 0 8px 32px rgba(0, 245, 255, 0.3);
                    }}
                    .camera-tile.dragging {{
                        opacity: 0.5;
                        transform: scale(0.95);
                    }}
                    .camera-tile .camera-name {{
                        font-size: 16px;
                        font-weight: 700;
                        color: #00f5ff;
                        margin-bottom: 8px;
                        text-align: center;
                    }}
                    .camera-tile .camera-index {{
                        font-size: 14px;
                        color: #8e8e93;
                        text-align: center;
                    }}
                    .camera-tile .camera-icon {{
                        font-size: 48px;
                        margin-bottom: 12px;
                    }}
                    .grid-cell {{
                        border: 1px dashed rgba(0, 245, 255, 0.15);
                        border-radius: 8px;
                        transition: all 0.2s ease;
                    }}
                    .grid-cell.drag-over {{
                        background: rgba(0, 245, 255, 0.1);
                        border-color: #00f5ff;
                        border-style: solid;
                    }}
                    .save-btn {{
                        background: #00f5ff;
                        color: #0f0f1a;
                        padding: 14px 32px;
                        border: none;
                        border-radius: 8px;
                        cursor: pointer;
                        font-size: 16px;
                        font-weight: 700;
                        transition: all 0.2s ease;
                    }}
                    .save-btn:hover {{
                        background: #00c8d4;
                        transform: translateY(-1px);
                        box-shadow: 0 4px 16px rgba(0, 245, 255, 0.4);
                    }}
                    .empty-tile {{
                        border: 2px dashed rgba(0, 245, 255, 0.2);
                        display: flex;
                        align-items: center;
                        justify-content: center;
                        color: #8e8e93;
                        font-size: 14px;
                    }}
                    .layout-info {{
                        background: rgba(26, 26, 46, 0.6);
                        backdrop-filter: blur(20px);
                        border-radius: 12px;
                        padding: 20px;
                        margin-bottom: 24px;
                        border: 1px solid rgba(0, 245, 255, 0.15);
                    }}
                    .layout-info h3 {{
                        font-size: 18px;
                        margin-bottom: 12px;
                        color: #00f5ff;
                    }}
                    .info-text {{
                        color: #8e8e93;
                        font-size: 14px;
                        line-height: 1.6;
                    }}
                </style>
            </head>
            <body>
                <div class="top-bar">
                    <a href="/store" class="back-link">← Back to Store Management</a>
                    <div style="display: flex; gap: 12px;">
                        <button class="save-btn" onclick="saveLayout()">💾 Save Layout</button>
                        <a href="/" class="back-link">Dashboard</a>
                    </div>
                </div>
                
                <div class="container">
                    <h1>📹 Camera Layout Manager</h1>
                    
                    <div class="layout-info">
                        <h3>How to Use:</h3>
                        <div class="info-text">
                            <p><strong>1.</strong> Choose a preset layout below to automatically arrange your cameras</p>
                            <p><strong>2.</strong> Drag and drop camera tiles to customize positions</p>
                            <p><strong>3.</strong> Camera tiles will snap to grid positions</p>
                            <p><strong>4.</strong> Click "Save Layout" to save your configuration</p>
                        </div>
                    </div>
                    
                    <div class="layout-controls">
                        <button class="preset-btn" onclick="applyPreset('1x1')">📺 1x1 (Single)</button>
                        <button class="preset-btn" onclick="applyPreset('2x2')">⊞ 2x2 (Quad)</button>
                        <button class="preset-btn" onclick="applyPreset('3x3')">⊞ 3x3 (Nine)</button>
                        <button class="preset-btn" onclick="applyPreset('4x4')">⊞ 4x4 (Sixteen)</button>
                        <button class="preset-btn" onclick="applyPreset('pip')">🖼️ PIP (Main + Small)</button>
                        <button class="preset-btn" onclick="applyPreset('horizontal')">⬌ Horizontal Split</button>
                        <button class="preset-btn" onclick="applyPreset('vertical')">⬍ Vertical Split</button>
                    </div>
                    
                    <div class="layout-grid" id="layoutGrid">
                        <!-- Grid cells will be generated by JavaScript -->
                    </div>
                </div>
                
                <script>
                    let cameras = {cameras_json};
                    let gridSize = 4;
                    let draggedCamera = null;
                    
                    // Initialize grid
                    function initializeGrid() {{
                        const grid = document.getElementById('layoutGrid');
                        grid.innerHTML = '';
                        
                        // Create grid cells
                        for (let y = 0; y < gridSize; y++) {{
                            for (let x = 0; x < gridSize; x++) {{
                                const cell = document.createElement('div');
                                cell.className = 'grid-cell';
                                cell.dataset.x = x;
                                cell.dataset.y = y;
                                cell.addEventListener('dragover', handleDragOver);
                                cell.addEventListener('drop', handleDrop);
                                cell.addEventListener('dragleave', handleDragLeave);
                                grid.appendChild(cell);
                            }}
                        }}
                        
                        // Place cameras
                        cameras.forEach(camera => {{
                            placeCameraTile(camera);
                        }});
                    }}
                    
                    function placeCameraTile(camera) {{
                        const tile = document.createElement('div');
                        tile.className = 'camera-tile';
                        tile.draggable = true;
                        tile.dataset.cameraId = camera.id;
                        tile.style.gridColumn = `${{camera.layout_x + 1}} / span ${{camera.layout_width}}`;
                        tile.style.gridRow = `${{camera.layout_y + 1}} / span ${{camera.layout_height}}`;
                        
                        tile.innerHTML = `
                            <div class="camera-icon">📹</div>
                            <div class="camera-name">${{camera.name}}</div>
                            <div class="camera-index">Camera ${{camera.camera_index}}</div>
                        `;
                        
                        tile.addEventListener('dragstart', handleDragStart);
                        tile.addEventListener('dragend', handleDragEnd);
                        
                        document.getElementById('layoutGrid').appendChild(tile);
                    }}
                    
                    function handleDragStart(e) {{
                        draggedCamera = e.target;
                        e.target.classList.add('dragging');
                        e.dataTransfer.effectAllowed = 'move';
                    }}
                    
                    function handleDragEnd(e) {{
                        e.target.classList.remove('dragging');
                    }}
                    
                    function handleDragOver(e) {{
                        e.preventDefault();
                        e.dataTransfer.dropEffect = 'move';
                        e.target.classList.add('drag-over');
                    }}
                    
                    function handleDragLeave(e) {{
                        e.target.classList.remove('drag-over');
                    }}
                    
                    function handleDrop(e) {{
                        e.preventDefault();
                        e.target.classList.remove('drag-over');
                        
                        if (draggedCamera && e.target.classList.contains('grid-cell')) {{
                            const x = parseInt(e.target.dataset.x);
                            const y = parseInt(e.target.dataset.y);
                            
                            // Update camera position
                            const cameraId = parseInt(draggedCamera.dataset.cameraId);
                            const camera = cameras.find(c => c.id === cameraId);
                            
                            if (camera) {{
                                camera.layout_x = x;
                                camera.layout_y = y;
                                
                                // Refresh grid
                                initializeGrid();
                            }}
                        }}
                    }}
                    
                    function applyPreset(layout) {{
                        // Remove active class from all buttons
                        document.querySelectorAll('.preset-btn').forEach(btn => btn.classList.remove('active'));
                        event.target.classList.add('active');
                        
                        switch(layout) {{
                            case '1x1':
                                // Single large view
                                if (cameras.length > 0) {{
                                    cameras[0].layout_x = 0;
                                    cameras[0].layout_y = 0;
                                    cameras[0].layout_width = 4;
                                    cameras[0].layout_height = 4;
                                }}
                                break;
                                
                            case '2x2':
                                // Quad view
                                cameras.forEach((cam, i) => {{
                                    if (i < 4) {{
                                        cam.layout_x = (i % 2) * 2;
                                        cam.layout_y = Math.floor(i / 2) * 2;
                                        cam.layout_width = 2;
                                        cam.layout_height = 2;
                                    }}
                                }});
                                break;
                                
                            case '3x3':
                                // 3x3 grid (9 cameras)
                                cameras.forEach((cam, i) => {{
                                    if (i < 9) {{
                                        const cellSize = Math.floor(gridSize / 3);
                                        cam.layout_x = (i % 3) * cellSize + Math.floor((i % 3) / 3);
                                        cam.layout_y = Math.floor(i / 3) * cellSize + Math.floor(Math.floor(i / 3) / 3);
                                        cam.layout_width = 1;
                                        cam.layout_height = 1;
                                    }}
                                }});
                                break;
                                
                            case '4x4':
                                // 4x4 grid
                                cameras.forEach((cam, i) => {{
                                    if (i < 16) {{
                                        cam.layout_x = i % 4;
                                        cam.layout_y = Math.floor(i / 4);
                                        cam.layout_width = 1;
                                        cam.layout_height = 1;
                                    }}
                                }});
                                break;
                                
                            case 'pip':
                                // Picture in picture
                                if (cameras.length > 0) {{
                                    cameras[0].layout_x = 0;
                                    cameras[0].layout_y = 0;
                                    cameras[0].layout_width = 4;
                                    cameras[0].layout_height = 4;
                                }}
                                if (cameras.length > 1) {{
                                    cameras[1].layout_x = 2;
                                    cameras[1].layout_y = 2;
                                    cameras[1].layout_width = 2;
                                    cameras[1].layout_height = 2;
                                }}
                                break;
                                
                            case 'horizontal':
                                // Horizontal split
                                if (cameras.length > 0) {{
                                    cameras[0].layout_x = 0;
                                    cameras[0].layout_y = 0;
                                    cameras[0].layout_width = 4;
                                    cameras[0].layout_height = 2;
                                }}
                                if (cameras.length > 1) {{
                                    cameras[1].layout_x = 0;
                                    cameras[1].layout_y = 2;
                                    cameras[1].layout_width = 4;
                                    cameras[1].layout_height = 2;
                                }}
                                break;
                                
                            case 'vertical':
                                // Vertical split
                                if (cameras.length > 0) {{
                                    cameras[0].layout_x = 0;
                                    cameras[0].layout_y = 0;
                                    cameras[0].layout_width = 2;
                                    cameras[0].layout_height = 4;
                                }}
                                if (cameras.length > 1) {{
                                    cameras[1].layout_x = 2;
                                    cameras[1].layout_y = 0;
                                    cameras[1].layout_width = 2;
                                    cameras[1].layout_height = 4;
                                }}
                                break;
                        }}
                        
                        initializeGrid();
                    }}
                    
                    async function saveLayout() {{
                        try {{
                            const promises = cameras.map(camera => 
                                fetch('/api/store/update_camera_layout', {{
                                    method: 'POST',
                                    headers: {{ 'Content-Type': 'application/json' }},
                                    body: JSON.stringify({{
                                        camera_id: camera.id,
                                        layout_x: camera.layout_x,
                                        layout_y: camera.layout_y,
                                        layout_width: camera.layout_width,
                                        layout_height: camera.layout_height
                                    }})
                                }})
                            );
                            
                            await Promise.all(promises);
                            alert('✅ Camera layout saved successfully!');
                        }} catch (err) {{
                            console.error('Error saving layout:', err);
                            alert('❌ Error saving camera layout');
                        }}
                    }}
                    
                    // Initialize on load
                    initializeGrid();
                </script>
            </body>
            </html>
            '''
            
            return html
        
        @self.app.route('/live_camera_layout')
        def live_camera_layout():
            """Live Camera Feed Layout with Drag-and-Drop and Resize"""
            store_data = self.store_database.get_first_store()
            if not store_data:
                store_id = self.store_database.create_store("My Store")
                store_data = self.store_database.get_store(store_id)
            
            cameras = self.store_database.get_cameras(store_data['id'])
            
            # Build cameras JSON for JavaScript
            import json
            cameras_json = json.dumps(cameras)
            
            html = f'''
            <!DOCTYPE html>
            <html>
            <head>
                <title>Live Camera Layout - Visenty</title>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <style>
                    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
                    body {{
                        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Inter', Arial, sans-serif;
                        background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 100%);
                        color: #fff;
                        padding: 0;
                        min-height: 100vh;
                        overflow: hidden;
                    }}
                    .top-bar {{
                        background: rgba(15, 15, 26, 0.95);
                        backdrop-filter: blur(20px);
                        padding: 15px 30px;
                        border-bottom: 1px solid rgba(0, 245, 255, 0.2);
                        box-shadow: 0 2px 20px rgba(0, 0, 0, 0.3);
                        display: flex;
                        justify-content: space-between;
                        align-items: center;
                        z-index: 1000;
                        position: relative;
                    }}
                    .back-link {{ 
                        color: #00f5ff;
                        text-decoration: none; 
                        font-weight: 600;
                        font-size: 14px;
                        transition: color 0.2s ease;
                    }}
                    .back-link:hover {{ color: #00c8d4; }}
                    .layout-container {{
                        position: relative;
                        width: 100vw;
                        height: calc(100vh - 70px);
                        background: rgba(26, 26, 46, 0.3);
                    }}
                    .camera-window {{
                        position: absolute;
                        background: rgba(15, 15, 26, 0.95);
                        border: 2px solid rgba(0, 245, 255, 0.4);
                        border-radius: 12px;
                        overflow: hidden;
                        cursor: move;
                        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.5);
                        transition: border-color 0.2s ease, box-shadow 0.2s ease;
                        display: flex;
                        flex-direction: column;
                    }}
                    .camera-window:hover {{
                        border-color: #00f5ff;
                        box-shadow: 0 12px 48px rgba(0, 245, 255, 0.3);
                    }}
                    .camera-window.dragging {{
                        opacity: 0.8;
                        cursor: grabbing;
                        z-index: 1000;
                    }}
                    .camera-header {{
                        background: linear-gradient(135deg, rgba(0, 245, 255, 0.15) 0%, rgba(0, 200, 212, 0.15) 100%);
                        padding: 8px 12px;
                        cursor: move;
                        display: flex;
                        justify-content: space-between;
                        align-items: center;
                        border-bottom: 1px solid rgba(0, 245, 255, 0.2);
                    }}
                    .camera-name {{
                        font-size: 14px;
                        font-weight: 600;
                        color: #00f5ff;
                    }}
                    .camera-controls {{
                        display: flex;
                        gap: 8px;
                    }}
                    .control-btn {{
                        background: rgba(255, 255, 255, 0.1);
                        border: 1px solid rgba(255, 255, 255, 0.2);
                        color: #fff;
                        padding: 4px 8px;
                        border-radius: 4px;
                        cursor: pointer;
                        font-size: 11px;
                        transition: all 0.2s ease;
                    }}
                    .control-btn:hover {{
                        background: rgba(0, 245, 255, 0.2);
                        border-color: #00f5ff;
                    }}
                    .camera-feed {{
                        flex: 1;
                        width: 100%;
                        height: 100%;
                        object-fit: cover;
                        background: #000;
                    }}
                    .resize-handle {{
                        position: absolute;
                        bottom: 0;
                        right: 0;
                        width: 20px;
                        height: 20px;
                        cursor: nwse-resize;
                        background: linear-gradient(135deg, transparent 0%, transparent 50%, rgba(0, 245, 255, 0.5) 50%, rgba(0, 245, 255, 0.8) 100%);
                        border-radius: 0 0 10px 0;
                    }}
                    .save-btn {{
                        background: #00f5ff;
                        color: #0f0f1a;
                        padding: 10px 24px;
                        border: none;
                        border-radius: 8px;
                        cursor: pointer;
                        font-size: 14px;
                        font-weight: 700;
                        transition: all 0.2s ease;
                    }}
                    .save-btn:hover {{
                        background: #00c8d4;
                        transform: translateY(-1px);
                        box-shadow: 0 4px 16px rgba(0, 245, 255, 0.4);
                    }}
                    .preset-controls {{
                        display: flex;
                        gap: 8px;
                        align-items: center;
                    }}
                    .preset-btn {{
                        padding: 8px 16px;
                        background: rgba(0, 245, 255, 0.1);
                        color: #00f5ff;
                        border: 1px solid rgba(0, 245, 255, 0.3);
                        border-radius: 6px;
                        cursor: pointer;
                        font-size: 13px;
                        font-weight: 600;
                        transition: all 0.2s ease;
                    }}
                    .preset-btn:hover {{
                        background: rgba(0, 245, 255, 0.2);
                        border-color: #00f5ff;
                    }}
                    .no-cameras {{
                        display: flex;
                        flex-direction: column;
                        align-items: center;
                        justify-content: center;
                        height: 100%;
                        color: #8e8e93;
                    }}
                    .no-cameras h2 {{
                        font-size: 24px;
                        margin-bottom: 12px;
                    }}
                </style>
            </head>
            <body>
                <div class="top-bar">
                    <div style="display: flex; gap: 20px; align-items: center;">
                        <a href="/store" class="back-link">← Back to Store</a>
                        <div class="preset-controls">
                            <span style="font-size: 12px; color: #8e8e93;">Quick Layout:</span>
                            <button class="preset-btn" onclick="applyGridLayout()">📐 Grid</button>
                            <button class="preset-btn" onclick="applyStackLayout()">📊 Stack</button>
                            <button class="preset-btn" onclick="applyPIPLayout()">🖼️ PIP</button>
                        </div>
                    </div>
                    <div style="display: flex; gap: 12px; align-items: center;">
                        <button class="save-btn" onclick="saveLayout()">💾 Save Layout</button>
                        <a href="/" class="back-link">Dashboard</a>
                    </div>
                </div>
                
                <div class="layout-container" id="layoutContainer">
                    <!-- Camera windows will be added here -->
                </div>
                
                <script>
                    const cameras = {cameras_json};
                    const cameraWindows = {{}};
                    let draggedElement = null;
                    let dragOffsetX = 0;
                    let dragOffsetY = 0;
                    let resizingElement = null;
                    let resizeStartX = 0;
                    let resizeStartY = 0;
                    let resizeStartWidth = 0;
                    let resizeStartHeight = 0;
                    
                    function initializeCameras() {{
                        const container = document.getElementById('layoutContainer');
                        
                        if (cameras.length === 0) {{
                            container.innerHTML = '<div class="no-cameras"><h2>No Cameras Configured</h2><p>Add cameras in Store Management to view them here</p></div>';
                            return;
                        }}
                        
                        cameras.forEach((cam, index) => {{
                            createCameraWindow(cam, index);
                        }});
                    }}
                    
                    function createCameraWindow(cam, index) {{
                        const container = document.getElementById('layoutContainer');
                        const windowDiv = document.createElement('div');
                        windowDiv.className = 'camera-window';
                        windowDiv.id = `camera-${{cam.id}}`;
                        
                        // Calculate initial position and size based on saved layout or defaults
                        const containerWidth = container.clientWidth;
                        const containerHeight = container.clientHeight;
                        
                        // Use saved layout or default grid positions
                        let x, y, width, height;
                        if (cam.layout_x !== undefined && cam.layout_width) {{
                            // Saved layout (treat as percentages)
                            x = (cam.layout_x / 100) * containerWidth;
                            y = (cam.layout_y / 100) * containerHeight;
                            width = (cam.layout_width / 100) * containerWidth;
                            height = (cam.layout_height / 100) * containerHeight;
                        }} else {{
                            // Default grid layout
                            const cols = Math.ceil(Math.sqrt(cameras.length));
                            const rows = Math.ceil(cameras.length / cols);
                            const cellWidth = containerWidth / cols;
                            const cellHeight = containerHeight / rows;
                            const row = Math.floor(index / cols);
                            const col = index % cols;
                            
                            x = col * cellWidth + 10;
                            y = row * cellHeight + 10;
                            width = cellWidth - 20;
                            height = cellHeight - 20;
                        }}
                        
                        windowDiv.style.left = x + 'px';
                        windowDiv.style.top = y + 'px';
                        windowDiv.style.width = width + 'px';
                        windowDiv.style.height = height + 'px';
                        
                        // Determine stream URL
                        let streamUrl;
                        if (cam.camera_url) {{
                            streamUrl = `/api/camera/stream/${{cam.id}}`;
                        }} else {{
                            streamUrl = `/api/camera/stream/${{cam.id}}`;
                        }}
                        
                        windowDiv.innerHTML = `
                            <div class="camera-header">
                                <div class="camera-name">${{cam.name}}</div>
                                <div class="camera-controls">
                                    <button class="control-btn" onclick="toggleCamera(${{cam.id}})">⏸</button>
                                    <button class="control-btn" onclick="removeCamera(${{cam.id}})">✕</button>
                                </div>
                            </div>
                            <img class="camera-feed" src="${{streamUrl}}" alt="${{cam.name}}" onerror="handleStreamError(this)">
                            <div class="resize-handle"></div>
                        `;
                        
                        container.appendChild(windowDiv);
                        cameraWindows[cam.id] = windowDiv;
                        
                        // Add drag listeners to header
                        const header = windowDiv.querySelector('.camera-header');
                        header.addEventListener('mousedown', startDrag);
                        
                        // Add resize listeners
                        const resizeHandle = windowDiv.querySelector('.resize-handle');
                        resizeHandle.addEventListener('mousedown', startResize);
                    }}
                    
                    function startDrag(e) {{
                        if (e.target.closest('.camera-controls')) return;
                        
                        draggedElement = e.target.closest('.camera-window');
                        draggedElement.classList.add('dragging');
                        
                        const rect = draggedElement.getBoundingClientRect();
                        dragOffsetX = e.clientX - rect.left;
                        dragOffsetY = e.clientY - rect.top;
                        
                        document.addEventListener('mousemove', drag);
                        document.addEventListener('mouseup', stopDrag);
                        e.preventDefault();
                    }}
                    
                    function drag(e) {{
                        if (!draggedElement) return;
                        
                        const container = document.getElementById('layoutContainer');
                        const containerRect = container.getBoundingClientRect();
                        
                        let newX = e.clientX - containerRect.left - dragOffsetX;
                        let newY = e.clientY - containerRect.top - dragOffsetY;
                        
                        // Constrain to container
                        newX = Math.max(0, Math.min(newX, containerRect.width - draggedElement.offsetWidth));
                        newY = Math.max(0, Math.min(newY, containerRect.height - draggedElement.offsetHeight));
                        
                        draggedElement.style.left = newX + 'px';
                        draggedElement.style.top = newY + 'px';
                    }}
                    
                    function stopDrag() {{
                        if (draggedElement) {{
                            draggedElement.classList.remove('dragging');
                            draggedElement = null;
                        }}
                        document.removeEventListener('mousemove', drag);
                        document.removeEventListener('mouseup', stopDrag);
                    }}
                    
                    function startResize(e) {{
                        resizingElement = e.target.closest('.camera-window');
                        resizeStartX = e.clientX;
                        resizeStartY = e.clientY;
                        resizeStartWidth = resizingElement.offsetWidth;
                        resizeStartHeight = resizingElement.offsetHeight;
                        
                        document.addEventListener('mousemove', resize);
                        document.addEventListener('mouseup', stopResize);
                        e.preventDefault();
                        e.stopPropagation();
                    }}
                    
                    function resize(e) {{
                        if (!resizingElement) return;
                        
                        const deltaX = e.clientX - resizeStartX;
                        const deltaY = e.clientY - resizeStartY;
                        
                        let newWidth = resizeStartWidth + deltaX;
                        let newHeight = resizeStartHeight + deltaY;
                        
                        // Min size constraints
                        newWidth = Math.max(200, newWidth);
                        newHeight = Math.max(150, newHeight);
                        
                        // Max size constraints (container bounds)
                        const container = document.getElementById('layoutContainer');
                        const containerRect = container.getBoundingClientRect();
                        const elemRect = resizingElement.getBoundingClientRect();
                        const maxWidth = containerRect.width - (elemRect.left - containerRect.left);
                        const maxHeight = containerRect.height - (elemRect.top - containerRect.top);
                        
                        newWidth = Math.min(newWidth, maxWidth);
                        newHeight = Math.min(newHeight, maxHeight);
                        
                        resizingElement.style.width = newWidth + 'px';
                        resizingElement.style.height = newHeight + 'px';
                    }}
                    
                    function stopResize() {{
                        resizingElement = null;
                        document.removeEventListener('mousemove', resize);
                        document.removeEventListener('mouseup', stopResize);
                    }}
                    
                    function toggleCamera(cameraId) {{
                        const windowDiv = cameraWindows[cameraId];
                        const img = windowDiv.querySelector('.camera-feed');
                        if (img.style.display === 'none') {{
                            img.style.display = 'block';
                        }} else {{
                            img.style.display = 'none';
                        }}
                    }}
                    
                    function removeCamera(cameraId) {{
                        if (confirm('Hide this camera from layout?')) {{
                            const windowDiv = cameraWindows[cameraId];
                            windowDiv.style.display = 'none';
                        }}
                    }}
                    
                    function handleStreamError(img) {{
                        img.alt = 'Camera stream unavailable';
                        img.style.background = 'linear-gradient(135deg, rgba(255, 0, 0, 0.2), rgba(0, 0, 0, 0.8))';
                    }}
                    
                    function applyGridLayout() {{
                        const container = document.getElementById('layoutContainer');
                        const containerWidth = container.clientWidth;
                        const containerHeight = container.clientHeight;
                        const cols = Math.ceil(Math.sqrt(cameras.length));
                        const rows = Math.ceil(cameras.length / cols);
                        const cellWidth = containerWidth / cols;
                        const cellHeight = containerHeight / rows;
                        
                        cameras.forEach((cam, index) => {{
                            const windowDiv = cameraWindows[cam.id];
                            if (!windowDiv) return;
                            
                            const row = Math.floor(index / cols);
                            const col = index % cols;
                            
                            windowDiv.style.left = (col * cellWidth + 10) + 'px';
                            windowDiv.style.top = (row * cellHeight + 10) + 'px';
                            windowDiv.style.width = (cellWidth - 20) + 'px';
                            windowDiv.style.height = (cellHeight - 20) + 'px';
                            windowDiv.style.display = 'flex';
                        }});
                    }}
                    
                    function applyStackLayout() {{
                        const container = document.getElementById('layoutContainer');
                        const containerWidth = container.clientWidth;
                        const containerHeight = container.clientHeight;
                        const cameraHeight = Math.min(containerHeight / cameras.length, 300);
                        
                        cameras.forEach((cam, index) => {{
                            const windowDiv = cameraWindows[cam.id];
                            if (!windowDiv) return;
                            
                            windowDiv.style.left = '10px';
                            windowDiv.style.top = (index * cameraHeight + 10) + 'px';
                            windowDiv.style.width = (containerWidth - 20) + 'px';
                            windowDiv.style.height = (cameraHeight - 20) + 'px';
                            windowDiv.style.display = 'flex';
                        }});
                    }}
                    
                    function applyPIPLayout() {{
                        const container = document.getElementById('layoutContainer');
                        const containerWidth = container.clientWidth;
                        const containerHeight = container.clientHeight;
                        
                        cameras.forEach((cam, index) => {{
                            const windowDiv = cameraWindows[cam.id];
                            if (!windowDiv) return;
                            
                            if (index === 0) {{
                                // Main camera
                                windowDiv.style.left = '10px';
                                windowDiv.style.top = '10px';
                                windowDiv.style.width = (containerWidth - 20) + 'px';
                                windowDiv.style.height = (containerHeight - 20) + 'px';
                            }} else {{
                                // PIP cameras
                                const pipWidth = 320;
                                const pipHeight = 240;
                                const pipCol = (index - 1) % 3;
                                const pipRow = Math.floor((index - 1) / 3);
                                
                                windowDiv.style.left = (containerWidth - pipWidth - 20 - (pipCol * (pipWidth + 10))) + 'px';
                                windowDiv.style.top = (20 + (pipRow * (pipHeight + 10))) + 'px';
                                windowDiv.style.width = pipWidth + 'px';
                                windowDiv.style.height = pipHeight + 'px';
                            }}
                            windowDiv.style.display = 'flex';
                        }});
                    }}
                    
                    async function saveLayout() {{
                        try {{
                            const container = document.getElementById('layoutContainer');
                            const containerWidth = container.clientWidth;
                            const containerHeight = container.clientHeight;
                            const promises = [];
                            
                            cameras.forEach(cam => {{
                                const windowDiv = cameraWindows[cam.id];
                                if (!windowDiv) return;
                                
                                // Save as percentages for responsiveness
                                const x = (parseInt(windowDiv.style.left) / containerWidth) * 100;
                                const y = (parseInt(windowDiv.style.top) / containerHeight) * 100;
                                const width = (windowDiv.offsetWidth / containerWidth) * 100;
                                const height = (windowDiv.offsetHeight / containerHeight) * 100;
                                
                                const promise = fetch('/api/store/update_camera_layout', {{
                                    method: 'POST',
                                    headers: {{ 'Content-Type': 'application/json' }},
                                    body: JSON.stringify({{
                                        camera_id: cam.id,
                                        layout_x: x,
                                        layout_y: y,
                                        layout_width: width,
                                        layout_height: height
                                    }})
                                }});
                                
                                promises.push(promise);
                            }});
                            
                            await Promise.all(promises);
                            alert('✅ Layout saved successfully!');
                        }} catch (err) {{
                            console.error('Error saving layout:', err);
                            alert('❌ Error saving layout');
                        }}
                    }}
                    
                    // Initialize on load
                    initializeCameras();
                    
                    // Handle window resize
                    window.addEventListener('resize', () => {{
                        // Could implement responsive repositioning here
                    }});
                </script>
            </body>
            </html>
            '''
            
            return html
        
        @self.app.route('/api/camera/stream/<int:camera_id>')
        def camera_stream(camera_id):
            """Stream endpoint for individual cameras"""
            def generate():
                # Find camera in database
                store_data = self.store_database.get_first_store()
                if not store_data:
                    return
                
                cameras = self.store_database.get_cameras(store_data['id'])
                camera = next((c for c in cameras if c['id'] == camera_id), None)
                
                if not camera:
                    return
                
                # Open camera source
                if camera.get('camera_url'):
                    cap = cv2.VideoCapture(camera['camera_url'])
                else:
                    cap = cv2.VideoCapture(camera['camera_index'])
                
                try:
                    while True:
                        ret, frame = cap.read()
                        if not ret:
                            break
                        
                        # Apply orientation
                        orientation = camera.get('orientation', 0)
                        if orientation == 90:
                            frame = cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
                        elif orientation == 180:
                            frame = cv2.rotate(frame, cv2.ROTATE_180)
                        elif orientation == 270:
                            frame = cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
                        
                        # Encode frame
                        ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
                        if not ret:
                            continue
                        
                        frame_bytes = buffer.tobytes()
                        yield (b'--frame\\r\\n'
                               b'Content-Type: image/jpeg\\r\\n\\r\\n' + frame_bytes + b'\\r\\n')
                        
                        time.sleep(0.033)  # ~30 FPS
                finally:
                    cap.release()
            
            return Response(generate(),
                          mimetype='multipart/x-mixed-replace; boundary=frame')
        
        @self.app.route('/api/store/update', methods=['POST'])
        def update_store():
            """Update store information"""
            try:
                data = request.json
                store_data = self.store_database.get_first_store()
                
                if store_data:
                    success = self.store_database.update_store(
                        store_data['id'],
                        name=data.get('name'),
                        phone=data.get('phone'),
                        email=data.get('email'),
                        logo_path=data.get('logo_path'),
                        address=data.get('address')
                    )
                    return jsonify({'success': success})
                else:
                    return jsonify({'success': False, 'error': 'No store found'})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})
        
        @self.app.route('/api/store/add_person', methods=['POST'])
        def add_person():
            """Add authorized person and generate QR code"""
            import qrcode
            from io import BytesIO
            import os
            
            try:
                data = request.json
                store_data = self.store_database.get_first_store()
                
                if not store_data:
                    return jsonify({'success': False, 'error': 'No store found'})
                
                # Add person
                person = self.store_database.add_authorized_person(
                    store_data['id'],
                    data.get('name'),
                    data.get('email'),
                    data.get('role')
                )
                
                if not person:
                    return jsonify({'success': False, 'error': 'Failed to add person'})
                
                # Generate QR code
                qr_dir = Path(config.DATABASE_PATH).parent / "qr_codes"
                qr_dir.mkdir(exist_ok=True)
                
                
                # Create QR code with access URL
                # Auto-detect IP if not explicitly set
                if config.PUBLIC_SERVER_URL:
                    # Use manually configured URL
                    base_url = config.PUBLIC_SERVER_URL.rstrip('/')
                    access_url = f"{base_url}/access/{person['access_key']}"
                    print(f"✅ [QR Code] Using configured URL: {access_url}")
                else:
                    # Auto-detect local IP address
                    try:
                        from network_utils import get_local_ip
                        local_ip = get_local_ip()
                        
                        if local_ip and local_ip not in ['127.0.0.1', '0.0.0.0', 'localhost']:
                            # Use auto-detected IP with actual server port
                            base_url = f"http://{local_ip}:{self.port}"
                            access_url = f"{base_url}/access/{person['access_key']}"
                            print(f"✅ [QR Code] Auto-detected IP: {local_ip}")
                            print(f"✅ [QR Code] Generated with URL: {access_url}")
                        else:
                            # Fallback - use host but warn
                            base_url = f"http://{self.host}:{self.port}"
                            access_url = f"{base_url}/access/{person['access_key']}"
                            print(f"⚠️  [QR Code] WARNING: Could not detect valid IP!")
                            print(f"⚠️  [QR Code] Using fallback URL: {access_url}")
                            print(f"⚠️  [QR Code] This will NOT work from mobile devices!")
                            print(f"⚠️  [QR Code] Solution: Set PUBLIC_SERVER_URL environment variable")
                    except Exception as e:
                        # Fallback on error
                        base_url = f"http://{self.host}:{self.port}"
                        access_url = f"{base_url}/access/{person['access_key']}"
                        print(f"❌ [QR Code] Error detecting IP: {e}")
                        print(f"⚠️  [QR Code] Using fallback URL: {access_url}")
                        print(f"⚠️  [QR Code] This will NOT work from mobile devices!")
                
                qr = qrcode.QRCode(
                    version=1,
                    error_correction=qrcode.constants.ERROR_CORRECT_L,
                    box_size=10,
                    border=4,
                )
                qr.add_data(access_url)
                qr.make(fit=True)
                
                qr_img = qr.make_image(fill_color="black", back_color="white")
                qr_path = qr_dir / f"qr_{person['id']}.png"
                qr_img.save(str(qr_path))
                
                # Update QR code path in database
                self.store_database.update_qr_code_path(person['id'], str(qr_path))
                
                return jsonify({
                    'success': True,
                    'access_key': person['access_key'],
                    'person_id': person['id']
                })
            except Exception as e:
                import traceback
                traceback.print_exc()
                return jsonify({'success': False, 'error': str(e)})
        
        @self.app.route('/api/store/toggle_person', methods=['POST'])
        def toggle_person():
            """Toggle person active status"""
            try:
                data = request.json
                success = self.store_database.toggle_person_status(data.get('person_id'))
                return jsonify({'success': success})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})
        
        @self.app.route('/api/store/delete_person', methods=['POST'])
        def delete_person_store():
            """Delete authorized person"""
            import os
            
            try:
                data = request.json
                person_id = data.get('person_id')
                
                # Get person data to delete QR code
                persons = self.store_database.get_authorized_persons(
                    self.store_database.get_first_store()['id']
                )
                person = next((p for p in persons if p['id'] == person_id), None)
                
                if person and person['qr_code_path']:
                    try:
                        os.remove(person['qr_code_path'])
                    except:
                        pass
                
                success = self.store_database.delete_person(person_id)
                return jsonify({'success': success})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})
        
        @self.app.route('/api/store/add_camera', methods=['POST'])
        def add_camera():
            """Add a camera configuration"""
            try:
                data = request.json
                store_data = self.store_database.get_first_store()
                
                if not store_data:
                    return jsonify({'success': False, 'error': 'No store found'})
                
                camera_id = self.store_database.add_camera(
                    store_data['id'],
                    data.get('name'),
                    camera_index=data.get('camera_index'),
                    camera_url=data.get('camera_url'),
                    orientation=data.get('orientation', 0)
                )
                
                if camera_id:
                    return jsonify({'success': True, 'camera_id': camera_id})
                else:
                    return jsonify({'success': False, 'error': 'Failed to add camera'})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})
        
        @self.app.route('/api/store/update_camera', methods=['POST'])
        def update_camera_store():
            """Update camera configuration"""
            try:
                data = request.json
                camera_id = data.get('camera_id')
                
                success = self.store_database.update_camera(
                    camera_id,
                    name=data.get('name'),
                    camera_index=data.get('camera_index'),
                    orientation=data.get('orientation')
                )
                
                return jsonify({'success': success})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})
        
        @self.app.route('/api/store/toggle_camera', methods=['POST'])
        def toggle_camera_store():
            """Toggle camera active status"""
            try:
                data = request.json
                success = self.store_database.toggle_camera_status(data.get('camera_id'))
                return jsonify({'success': success})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})
        
        @self.app.route('/api/store/delete_camera', methods=['POST'])
        def delete_camera_store():
            """Delete a camera configuration"""
            try:
                data = request.json
                success = self.store_database.delete_camera(data.get('camera_id'))
                return jsonify({'success': success})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})
        
        @self.app.route('/api/store/update_camera_layout', methods=['POST'])
        def update_camera_layout_api():
            """Update camera layout position and size"""
            try:
                data = request.json
                success = self.store_database.update_camera_layout(
                    data.get('camera_id'),
                    data.get('layout_x'),
                    data.get('layout_y'),
                    data.get('layout_width'),
                    data.get('layout_height')
                )
                return jsonify({'success': success})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)})
        
        @self.app.route('/store_qr/<int:person_id>')
        def serve_qr_code(person_id):
            """Serve QR code image"""
            try:
                store_data = self.store_database.get_first_store()
                persons = self.store_database.get_authorized_persons(store_data['id'])
                person = next((p for p in persons if p['id'] == person_id), None)
                
                if person and person['qr_code_path']:
                    from flask import send_file
                    return send_file(person['qr_code_path'], mimetype='image/png')
                else:
                    return "QR code not found", 404
            except Exception as e:
                return f"Error: {str(e)}", 500
        
        @self.app.route('/api/debug/qr_config', methods=['GET'])
        def debug_qr_config():
            """Debug endpoint to check QR code configuration"""
            try:
                from network_utils import get_local_ip
                
                local_ip = get_local_ip()
                env_url = os.environ.get('PUBLIC_SERVER_URL')
                config_url = config.PUBLIC_SERVER_URL
                
                # Determine what URL would be used for QR codes
                if config_url:
                    qr_base_url = config_url.rstrip('/')
                elif local_ip and local_ip not in ['127.0.0.1', '0.0.0.0', 'localhost']:
                    qr_base_url = f"http://{local_ip}:{self.port}"
                else:
                    qr_base_url = f"http://{self.host}:{self.port}"
                
                return jsonify({
                    'server_host': self.host,
                    'server_port': self.port,
                    'detected_local_ip': local_ip,
                    'environment_PUBLIC_SERVER_URL': env_url,
                    'config_PUBLIC_SERVER_URL': config_url,
                    'qr_code_base_url': qr_base_url,
                    'status': 'ok' if local_ip and local_ip not in ['127.0.0.1', '0.0.0.0', 'localhost'] else 'warning',
                    'message': 'QR codes will use auto-detected IP' if local_ip else 'Could not detect IP - QR codes may not work from mobile'
                })
            except Exception as e:
                import traceback
                traceback.print_exc()
                return jsonify({'error': str(e), 'traceback': traceback.format_exc()}), 500
        
        @self.app.route('/api/validate_access', methods=['GET'])
        def validate_access():
            """Validate QR code access key for mobile app"""
            try:
                access_key = request.args.get('access_key')
                
                if not access_key:
                    return jsonify({'success': False, 'message': 'No access key provided'}), 400
                
                person = self.store_database.get_person_by_access_key(access_key)
                
                if not person:
                    return jsonify({'success': False, 'message': 'Invalid access key'}), 401
                
                if not person['is_active']:
                    return jsonify({'success': False, 'message': 'Access deactivated'}), 403
                
                # Update last access time
                self.store_database.update_last_access(person['id'])
                
                # Get store data
                store_data = self.store_database.get_store(person['store_id'])
                
                return jsonify({
                    'success': True,
                    'person': {
                        'id': person['id'],
                        'name': person['name'],
                        'email': person['email'],
                        'role': person['role']
                    },
                    'store': {
                        'id': store_data['id'] if store_data else None,
                        'name': store_data['name'] if store_data else 'N/A',
                        'address': store_data.get('address') if store_data else None
                    }
                })
            except Exception as e:
                import traceback
                traceback.print_exc()
                return jsonify({'success': False, 'message': f'Server error: {str(e)}'}), 500
        
        @self.app.route('/api/store/info', methods=['GET'])
        def get_store_info_api():
            """Get store information (requires valid access key)"""
            try:
                access_key = request.args.get('access_key')
                person = self.store_database.get_person_by_access_key(access_key)
                
                if not person or not person['is_active']:
                    return jsonify({'success': False, 'message': 'Unauthorized'}), 401
                
                store_data = self.store_database.get_first_store()
                return jsonify(store_data if store_data else {})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)}), 500
        
        @self.app.route('/api/persons', methods=['GET'])
        def get_all_persons_api():
            """Get all persons (requires valid access key)"""
            try:
                access_key = request.args.get('access_key')
                person = self.store_database.get_person_by_access_key(access_key)
                
                if not person or not person['is_active']:
                    return jsonify({'success': False, 'message': 'Unauthorized'}), 401
                
                persons = self.database.get_all_persons()
                return jsonify({'success': True, 'persons': persons})
            except Exception as e:
                return jsonify({'success': False, 'error': str(e)}), 500
        
        @self.app.route('/access/<access_key>')
        def access_data(access_key):
            """Access page for authorized users via QR code"""
            try:
                person = self.store_database.get_person_by_access_key(access_key)
                
                if not person:
                    return '''
                    <!DOCTYPE html>
                    <html>
                    <head>
                        <title>Access Denied</title>
                        <style>
                            body {
                                font-family: Arial, sans-serif;
                                background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 100%);
                                color: #fff;
                                display: flex;
                                align-items: center;
                                justify-content: center;
                                height: 100vh;
                                margin: 0;
                            }
                            .message {
                                text-align: center;
                                padding: 40px;
                                background: rgba(26, 26, 46, 0.8);
                                border-radius: 16px;
                                border: 1px solid rgba(255, 59, 48, 0.3);
                            }
                        </style>
                    </head>
                    <body>
                        <div class="message">
                            <h1>❌ Access Denied</h1>
                            <p>Invalid access key</p>
                        </div>
                    </body>
                    </html>
                    '''
                
                if not person['is_active']:
                    return '''
                    <!DOCTYPE html>
                    <html>
                    <head>
                        <title>Access Denied</title>
                        <style>
                            body {
                                font-family: Arial, sans-serif;
                                background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 100%);
                                color: #fff;
                                display: flex;
                                align-items: center;
                                justify-content: center;
                                height: 100vh;
                                margin: 0;
                            }
                            .message {
                                text-align: center;
                                padding: 40px;
                                background: rgba(26, 26, 46, 0.8);
                                border-radius: 16px;
                                border: 1px solid rgba(255, 59, 48, 0.3);
                            }
                        </style>
                    </head>
                    <body>
                        <div class="message">
                            <h1>⚠️ Access Deactivated</h1>
                            <p>Your access has been deactivated. Please contact the administrator.</p>
                        </div>
                    </body>
                    </html>
                    '''
                
                # Update last access time
                self.store_database.update_last_access(person['id'])
                
                # Get store data
                store_data = self.store_database.get_store(person['store_id'])
                
                # Redirect to main dashboard with welcome message
                return f'''
                <!DOCTYPE html>
                <html>
                <head>
                    <title>Welcome - Visenty</title>
                    <meta charset="UTF-8">
                    <style>
                        body {{
                            font-family: Arial, sans-serif;
                            background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 100%);
                            color: #fff;
                            display: flex;
                            align-items: center;
                            justify-content: center;
                            height: 100vh;
                            margin: 0;
                        }}
                        .message {{
                            text-align: center;
                            padding: 40px;
                            background: rgba(26, 26, 46, 0.8);
                            border-radius: 16px;
                            border: 1px solid rgba(0, 245, 255, 0.3);
                        }}
                        .btn {{
                            display: inline-block;
                            margin-top: 20px;
                            padding: 12px 32px;
                            background: #00f5ff;
                            color: #fff;
                            text-decoration: none;
                            border-radius: 8px;
                            font-weight: 600;
                            transition: all 0.2s ease;
                        }}
                        .btn:hover {{
                            background: #00c8d4;
                            transform: translateY(-2px);
                        }}
                    </style>
                </head>
                <body>
                    <div class="message">
                        <h1>✅ Access Granted</h1>
                        <h2>Welcome, {person['name']}!</h2>
                        <p>Store: {store_data['name'] if store_data else 'N/A'}</p>
                        <p>Role: {person['role'] or 'Authorized User'}</p>
                        <a href="/" class="btn">View Dashboard</a>
                    </div>
                </body>
                </html>
                '''
            except Exception as e:
                import traceback
                traceback.print_exc()
                return f"Error: {str(e)}", 500
    
    def generate_frames(self):
        """Generate video frames"""
        while True:
            frame_to_send = None
            with self.frame_lock:
                if self.current_frame is not None:
                    frame_to_send = self.current_frame.copy()
            
            if frame_to_send is not None:
                try:
                    # Encode frame as JPEG with quality settings
                    encode_params = [cv2.IMWRITE_JPEG_QUALITY, 85]
                    ret, buffer = cv2.imencode('.jpg', frame_to_send, encode_params)
                    if ret:
                        frame_bytes = buffer.tobytes()
                        yield (b'--frame\r\n'
                               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                    else:
                        print("Warning: Failed to encode frame")
                except Exception as e:
                    print(f"Error encoding frame: {e}")
            
            time.sleep(0.033)  # ~30 FPS
    
    def apply_camera_orientation(self, frame):
        """Apply camera orientation transformation to frame"""
        if self.camera_orientation == 0:
            return frame
        elif self.camera_orientation == 90:
            return cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
        elif self.camera_orientation == 180:
            return cv2.rotate(frame, cv2.ROTATE_180)
        elif self.camera_orientation == 270:
            return cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
        else:
            return frame
    
    def process_frame(self, frame):
        """Process a single frame"""
        self.frame_count += 1
        
        # Ensure frame is valid before processing
        if frame is None or frame.size == 0:
            return frame
        
        # Apply camera orientation
        frame = self.apply_camera_orientation(frame)
        
        # Detect people
        try:
            detections = self.detector.detect(frame)
        except Exception as e:
            print(f"Error in detection: {e}")
            detections = []
        
        # Update tracker
        try:
            tracks = self.tracker.update(detections, frame)
        except Exception as e:
            print(f"Error in tracking: {e}")
            tracks = []
        
        # Process face recognition (every N frames for performance)
        # Always try to assign person IDs to tracks
        
        # Track continuity: Keep track of recently seen track->person mappings
        if not hasattr(self, 'recent_track_positions'):
            self.recent_track_positions = {}  # track_id -> (person_id, bbox, frame_num)
        
        # Get current track IDs
        current_track_ids = {track['track_id'] for track in tracks}
        
        # Identify lost tracks (tracks we had before but don't see now)
        lost_tracks = {}  # track_id -> (person_id, bbox, frames_ago)
        for old_track_id, (person_id, bbox, frame_num) in list(self.recent_track_positions.items()):
            frames_ago = self.frame_count - frame_num
            if old_track_id not in current_track_ids:
                if frames_ago < 10:  # Only consider recently lost tracks
                    if not person_id.startswith("Track-"):
                        lost_tracks[old_track_id] = (person_id, bbox, frames_ago)
                elif frames_ago > 30:
                    # Clean up very old entries
                    del self.recent_track_positions[old_track_id]
        
        # First pass: Initialize tracks and try to match with recently lost tracks
        for track in tracks:
            track_id = track['track_id']
            bbox = track['bbox']
            
            # Check if this is a new track
            if track_id not in self.track_to_person:
                # Try to match with recently lost track based on position
                best_match_person_id = None
                best_iou = 0.3  # Minimum IoU to consider a match
                
                for old_track_id, (person_id, old_bbox, frames_ago) in lost_tracks.items():
                    # Calculate IoU between current bbox and old bbox
                    iou = self._calculate_iou(bbox, old_bbox)
                    if iou > best_iou:
                        # Check if this person_id isn't already assigned to another current track
                        if person_id not in [self.track_to_person.get(tid) for tid in current_track_ids if tid != track_id]:
                            best_iou = iou
                            best_match_person_id = person_id
                
                if best_match_person_id:
                    # Transfer person ID from lost track to this track
                    self.track_to_person[track_id] = best_match_person_id
                    print(f"✓ Transferred {best_match_person_id} to new track {track_id} (IoU: {best_iou:.2f})")
                else:
                    # No match found, initialize as new track
                    self.track_to_person[track_id] = f"Track-{track_id}"
            
            current_id = self.track_to_person[track_id]
            
            # Update recent positions for all tracks with real person IDs
            if not current_id.startswith("Track-"):
                self.recent_track_positions[track_id] = (current_id, bbox, self.frame_count)
                # Update last seen in database
                if self.frame_count % 30 == 0:  # Less frequent database updates
                    self.database.update_last_seen(current_id)
        
        # Second pass: Process face recognition for unidentified tracks
        # Collect all recognition results first to handle duplicate IDs
        if self.frame_count % config.FACE_RECOGNITION_INTERVAL == 0:
            recognition_candidates = []  # List of (track_id, person_id, confidence, face_img, bbox)
            
            for track in tracks:
                track_id = track['track_id']
                current_id = self.track_to_person[track_id]
                
                # Skip tracks that already have a real person ID
                if not current_id.startswith("Track-"):
                    continue
                
                try:
                    # Try to detect and recognize face
                    face_img = self.face_recognizer.detect_and_extract_face(frame, track['bbox'])
                    
                    if face_img is not None:
                        recognition_result = self.face_recognizer.recognize_face(frame, track['bbox'])
                        
                        if recognition_result:
                            person_id, confidence = recognition_result
                            recognition_candidates.append({
                                'track_id': track_id,
                                'person_id': person_id,
                                'confidence': confidence,
                                'face_img': face_img,
                                'bbox': track['bbox']
                            })
                        else:
                            # No match found, mark for new person creation
                            recognition_candidates.append({
                                'track_id': track_id,
                                'person_id': None,
                                'confidence': 0.0,
                                'face_img': face_img,
                                'bbox': track['bbox']
                            })
                except Exception as e:
                    print(f"Error in face recognition for track {track_id}: {e}")
            
            # Now handle duplicate person IDs - only assign to best match
            person_id_assignments = {}  # person_id -> best candidate
            new_person_candidates = []  # Candidates that need new IDs
            
            for candidate in recognition_candidates:
                track_id = candidate['track_id']
                person_id = candidate['person_id']
                confidence = candidate['confidence']
                
                if person_id is None:
                    # No recognition, needs new ID
                    new_person_candidates.append(candidate)
                else:
                    # Check if this person_id is already assigned in current frame
                    current_person_assigned_tracks = [tid for tid, pid in self.track_to_person.items() 
                                                     if pid == person_id and not pid.startswith("Track-")]
                    
                    if current_person_assigned_tracks:
                        # Person ID already assigned to another track in this frame
                        # Force this track to be a new person
                        print(f"⚠ Person {person_id} already assigned in frame, forcing track {track_id} as new person")
                        candidate['person_id'] = None
                        new_person_candidates.append(candidate)
                    elif person_id in person_id_assignments:
                        # Duplicate! Compare confidences
                        existing = person_id_assignments[person_id]
                        if confidence > existing['confidence']:
                            # This candidate is better, demote the previous one
                            new_person_candidates.append(existing)
                            person_id_assignments[person_id] = candidate
                        else:
                            # Keep existing, demote this one
                            new_person_candidates.append(candidate)
                    else:
                        # First candidate for this person ID
                        person_id_assignments[person_id] = candidate
            
            # Assign recognized persons (best matches only)
            for person_id, candidate in person_id_assignments.items():
                track_id = candidate['track_id']
                confidence = candidate['confidence']
                
                old_id = self.track_to_person.get(track_id)
                self.track_to_person[track_id] = person_id
                self.tracker.assign_person_id(track_id, person_id)
                self.database.update_last_seen(person_id)
                
                # Check if known offender entering frame
                if person_id in self.known_offenders and (not old_id or old_id != person_id):
                    person_name = self.database.get_person_name(person_id) if hasattr(self.database, 'get_person_name') else None
                    self.notification_id_counter += 1
                    notification = {
                        'id': f'notif_{self.notification_id_counter}',
                        'type': 'offender',
                        'person_id': person_id,
                        'person_name': person_name,
                        'details': 'Known offender detected in frame',
                        'timestamp': time.time()
                    }
                    self.notifications.append(notification)
                    if len(self.notifications) > 200:
                        self.notifications = self.notifications[-200:]
                
                # Update face image if person doesn't have one
                face_img = candidate['face_img']
                if self.database.get_face_image(person_id) is None:
                    if face_img is not None and isinstance(face_img, np.ndarray):
                        try:
                            import cv2
                            if face_img.dtype != np.uint8:
                                if face_img.max() <= 1.0:
                                    face_img = (face_img * 255).astype(np.uint8)
                                else:
                                    face_img = face_img.astype(np.uint8)
                            face_img_bgr = cv2.cvtColor(face_img, cv2.COLOR_RGB2BGR) if len(face_img.shape) == 3 and face_img.shape[2] == 3 else face_img
                            self.database.save_face_image(person_id, face_img_bgr)
                            print(f"✓ Updated face image for person {person_id}")
                        except Exception as e:
                            print(f"⚠ Error updating face image: {e}")
                
                print(f"✓ Recognized person {person_id} (confidence: {confidence:.2f})")
            
            # Create new persons for unmatched candidates
            for candidate in new_person_candidates:
                track_id = candidate['track_id']
                face_img = candidate['face_img']
                bbox = candidate['bbox']
                
                # Create new person ID
                person_id = self.database.get_next_person_id()
                self.track_to_person[track_id] = person_id
                self.tracker.assign_person_id(track_id, person_id)
                
                # Add person to database
                self.database.add_person(person_id)
                
                # Create notification for new person (only if setting is enabled)
                if self.show_new_person_events:
                    self.notification_id_counter += 1
                    notification = {
                        'id': f'notif_{self.notification_id_counter}',
                        'type': 'new_person',
                        'person_id': person_id,
                        'person_name': None,
                        'details': 'New person detected and registered',
                        'timestamp': time.time()
                    }
                    self.notifications.append(notification)
                    if len(self.notifications) > 200:
                        self.notifications = self.notifications[-200:]
                
                # Register face embedding
                success = self.face_recognizer.register_new_face(frame, bbox, person_id)
                if success:
                    print(f"✓ Registered NEW person: {person_id} with face embedding")
                else:
                    print(f"⚠ Registered person {person_id} but face embedding failed")
                    # Try to extract and save embedding manually
                    try:
                        embedding = self.face_recognizer.extract_embedding(face_img)
                        if embedding is not None:
                            self.database.add_face_embedding(person_id, embedding)
                            print(f"✓ Manually saved face embedding for person {person_id}")
                    except Exception as e:
                        print(f"Error manually saving embedding: {e}")
        
        # Store current tracks for click detection
        self.current_tracks = tracks
        
        # Cleanup old tracks
        self.tracker.cleanup_old_tracks()
        
        # Shoplifting detection runs IN PARALLEL with face recognition and tracking
        # It's completely independent - just adds theft detection on top of existing features
        # This runs for ALL tracks (both recognized people and new tracks)
        if self.shoplifting_detector.is_enabled():
            # Run detection based on interval setting
            # This is completely independent of face recognition - runs simultaneously
            should_check = (self.frame_count % config.SHOPLIFTING_DETECTION_INTERVAL == 0)
            
            if should_check:
                for track in tracks:
                    track_id = track['track_id']
                    person_id = self.track_to_person.get(track_id)
                    
                    # Use person_id if available, otherwise use track_id
                    # Shoplifting detection works on ALL tracks regardless of recognition status
                    detection_person_id = person_id if (person_id and not str(person_id).startswith("Track-")) else f"Track-{track_id}"
                    
                    # Expand bbox to include context around person (shelf area, pockets, etc.)
                    # This helps detect actions like placing items on shelves or hiding in pockets
                    x1, y1, x2, y2 = track['bbox']
                    h, w = frame.shape[:2]
                    
                    # Expand bbox more aggressively to capture:
                    # - Shelf area behind person (100% expansion horizontally)
                    # - Pocket/hand area (75% expansion on sides and bottom)
                    expand_x = int((x2 - x1) * 1.0)  # More horizontal expansion for shelves
                    expand_y_top = int((y2 - y1) * 0.3)  # Less expansion upward
                    expand_y_bottom = int((y2 - y1) * 0.75)  # More expansion downward for pockets/hands
                    
                    expanded_bbox = (
                        max(0, x1 - expand_x),
                        max(0, y1 - expand_y_top),
                        min(w, x2 + expand_x),
                        min(h, y2 + expand_y_bottom)
                    )
                    
                    # Run shoplifting detection - this is ADDITIVE, doesn't affect other systems
                    # It runs independently and just adds theft detection on top
                    
                    # Log detection status every 30 frames
                    if self.frame_count % 30 == 0:
                        enabled_status = "✅ ENABLED" if self.shoplifting_detector.is_enabled() else "⚪ DISABLED"
                        current_model = self.shoplifting_detector.get_current_model()
                        model_name = current_model.model_name if current_model else "Unknown"
                        print(f"\n🔍 [Shoplifting Detection Status] Frame {self.frame_count}")
                        print(f"   Status: {enabled_status}")
                        print(f"   Model: {model_name}")
                        print(f"   Person in frame: {detection_person_id}")
                        if not self.shoplifting_detector.is_enabled():
                            print(f"   💡 Toggle 'Shoplifting' button to ON in web UI to enable detection\n")
                    
                    try:
                        is_shoplifting, confidence = self.shoplifting_detector.detect(frame, expanded_bbox, detection_person_id)
                    except Exception as e:
                        # If shoplifting detection fails, don't crash - just log and continue
                        # All other systems (tracking, face recognition) continue normally
                        if self.frame_count % 30 == 0:  # Log every 30 frames to avoid spam
                            print(f"  [Shoplifting] Error in detection (non-critical): {e}")
                        is_shoplifting, confidence = False, 0.0
                    
                    # ALWAYS log detection results for debugging (every 10 frames) - ONLY if enabled
                    if self.shoplifting_detector.is_enabled() and self.frame_count % 10 == 0:
                        current_model = self.shoplifting_detector.get_current_model()
                        model_name = current_model.model_name if current_model else "Unknown"
                        threshold = current_model.confidence_threshold if current_model else 0.5
                        print(f"  [Shoplifting] Frame {self.frame_count}: Person {detection_person_id}: model={model_name}, confidence={confidence:.3f}, threshold={threshold:.3f}, detected={is_shoplifting}")
                    
                    if is_shoplifting:
                        # Check if this is a new incident (not duplicate detection within 5 seconds)
                        current_time = time.time()
                        is_new_incident = True
                        for existing_incident in self.shoplifting_incidents[-10:]:  # Check last 10 incidents
                            if (existing_incident.get('person_id') == detection_person_id and 
                                current_time - existing_incident.get('timestamp', 0) < 5.0):
                                is_new_incident = False
                                break
                        
                        if is_new_incident:
                            # Create unique incident
                            incident_id = len(self.shoplifting_incidents) + 1
                            
                            # Add alert
                            alert = {
                                'person_id': detection_person_id,
                                'confidence': confidence,
                                'detected': True,
                                'timestamp': current_time,
                                'incident_id': incident_id
                            }
                            self.shoplifting_alerts.append(alert)
                            
                            # Store unique incident
                            incident = {
                                'incident_id': incident_id,
                                'person_id': detection_person_id,
                                'confidence': confidence,
                                'timestamp': current_time
                            }
                            self.shoplifting_incidents.append(incident)
                            
                            # Mark as known offender
                            self.known_offenders.add(detection_person_id)
                            
                            # Mark person as offender in database
                            if not str(detection_person_id).startswith("Track-"):
                                try:
                                    if hasattr(self.database, 'mark_as_offender'):
                                        self.database.mark_as_offender(detection_person_id)
                                    else:
                                        # Fallback: Add a metadata field to mark them
                                        person_info = self.database.get_person(detection_person_id)
                                        if person_info:
                                            # Store offender status in database
                                            self.database.cursor.execute(
                                                "UPDATE persons SET is_offender = 1 WHERE person_id = ?",
                                                (detection_person_id,)
                                            )
                                            self.database.conn.commit()
                                except Exception as e:
                                    print(f"Warning: Could not mark person {detection_person_id} as offender: {e}")
                            
                            # Get person name and face image
                            person_name = None
                            if not detection_person_id.startswith("Track-"):
                                person_name = self.database.get_person_name(detection_person_id) if hasattr(self.database, 'get_person_name') else None
                            
                            # Create notification with incident ID
                            self.notification_id_counter += 1
                            notification = {
                                'id': f'notif_{self.notification_id_counter}',
                                'type': 'shoplifting',
                                'person_id': detection_person_id,
                                'person_name': person_name,
                                'details': f'Confidence: {(confidence * 100):.1f}%',
                                'timestamp': current_time,
                                'incident_id': incident_id
                            }
                            self.notifications.append(notification)
                            
                            # Auto-record shoplifting incident (save video clip automatically)
                            video_path = self._start_shoplifting_recording(incident_id, frame)
                            
                            # Save evidence for shoplifting incident
                            evidence_meta = {
                                'type': 'shoplifting',
                                'path': video_path,  # Use auto-recorded video, not manual recording
                                'timestamp': current_time,
                                'person_ids': [detection_person_id],
                                'incident_id': incident_id,
                                'metadata': {
                                    'confidence': confidence,
                                    'person_id': detection_person_id,
                                    'person_name': person_name
                                }
                            }
                            self.evidence_files.append(evidence_meta)
                            
                            print(f"[!] SHOPLIFTING INCIDENT #{incident_id} DETECTED! Person {detection_person_id} - Confidence: {confidence:.2f}")
                            
                            # Keep only last 50 incidents
                            if len(self.shoplifting_incidents) > 50:
                                self.shoplifting_incidents = self.shoplifting_incidents[-50:]
                            
                            # Keep only last 50 alerts
                            if len(self.shoplifting_alerts) > 50:
                                self.shoplifting_alerts = self.shoplifting_alerts[-50:]
                            
                            # Keep only last 200 notifications
                            if len(self.notifications) > 200:
                                self.notifications = self.notifications[-200:]
        
        # Get person names for display
        track_to_name = {}
        track_to_offender = {}
        for track in tracks:
            track_id = track['track_id']
            person_id = self.track_to_person.get(track_id)
            if person_id and not str(person_id).startswith("Track-"):
                name = self.database.get_person_name(person_id)
                if name:
                    track_to_name[track_id] = name
                
                # Check if person is an offender
                is_offender = self.database.is_offender(person_id)
                
                # Also check for recent shoplifting detections (within last 5 alerts)
                recent_shoplifting = any(
                    a.get('person_id') == person_id and a.get('detected')
                    for a in self.shoplifting_alerts[-5:]
                )
                
                # Mark as offender if they're in database as offender OR have recent shoplifting detection
                track_to_offender[track_id] = is_offender or recent_shoplifting
        
        # Visualize - ALWAYS draw tracks FIRST, regardless of shoplifting detection status
        # Shoplifting detection is ADDITIVE and doesn't affect track visualization
        if len(tracks) > 0:
            try:
                vis_frame = self.visualizer.draw_tracks(frame, tracks, self.track_to_person, track_to_name, track_to_offender)
            except Exception as e:
                # If track drawing fails, log error but still show frame
                if self.frame_count % 60 == 0:  # Log every 60 frames to avoid spam
                    print(f"  [Visualization] Error drawing tracks: {e}")
                vis_frame = frame.copy()
        else:
            # No tracks detected, but still show the frame
            vis_frame = frame.copy()
            # Debug output every 30 frames
            if self.frame_count % 30 == 0:
                print(f"Frame {self.frame_count}: {len(detections)} detections, {len(tracks)} tracks")
        
        # Draw shoplifting alerts on frame (ADDITIVE - draws on top of existing boxes)
        # This runs AFTER tracks are drawn, so it just adds red warning boxes
        if self.shoplifting_detector.is_enabled() and len(tracks) > 0:
            for track in tracks:
                try:
                    track_id = track['track_id']
                    person_id = self.track_to_person.get(track_id)
                    
                    # Check if this person has recent shoplifting detection
                    recent_alerts = [a for a in self.shoplifting_alerts[-5:] if a.get('person_id') == person_id and a.get('detected')]
                    if recent_alerts:
                        bbox = track['bbox']
                        x1, y1, x2, y2 = bbox
                        # Draw red warning box ON TOP of existing track box
                        cv2.rectangle(vis_frame, (x1, y1), (x2, y2), (0, 0, 255), 4)
                        cv2.putText(vis_frame, "SHOPLIFTING!", (x1, y1 - 10),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2, cv2.LINE_AA)
                except Exception as e:
                    # If drawing shoplifting alert fails, don't break visualization
                    if self.frame_count % 60 == 0:
                        print(f"  [Visualization] Error drawing shoplifting alert: {e}")
                    continue
        
        # Calculate FPS
        self.fps_frame_count += 1
        if self.fps_frame_count >= 30:
            self.fps = self.fps_frame_count / (time.time() - self.fps_start_time)
            self.fps_start_time = time.time()
            self.fps_frame_count = 0
        
        # Development info removed from video overlay - now shown in top bar only
        # vis_frame = self.visualizer.draw_fps(vis_frame, self.fps)
        # Count actual person IDs (not track IDs)
        # person_count = sum(1 for pid in self.track_to_person.values() if not str(pid).startswith("Track-"))
        # info = {
        #     "Tracks": len(tracks),
        #     "Persons": person_count,
        #     "Device": self.detector.device,
        #     "Frame": self.frame_count
        # }
        # vis_frame = self.visualizer.draw_info_panel(vis_frame, info)
        
        # Save frame to video if manual recording enabled
        if self.recording_enabled and self.video_writer is not None:
            try:
                self.video_writer.write(vis_frame)
            except Exception as e:
                print(f"Error writing frame to video: {e}")
        
        # Maintain buffer for shoplifting auto-recording (last 3 seconds)
        if hasattr(self, 'shoplifting_recording_buffer'):
            self.shoplifting_recording_buffer.append(vis_frame.copy())
        
        # Write to active shoplifting incident recordings (auto-record)
        if hasattr(self, 'shoplifting_recordings'):
            for incident_id, recording_info in list(self.shoplifting_recordings.items()):
                try:
                    writer = recording_info.get('writer')
                    if writer is not None:
                        writer.write(vis_frame)
                        recording_info['frames'] = recording_info.get('frames', 0) + 1
                        # Stop after 5 seconds (150 frames at 30fps)
                        if recording_info['frames'] >= 150:
                            self._stop_shoplifting_recording(incident_id)
                except Exception as e:
                    print(f"Error writing to shoplifting recording {incident_id}: {e}")
                    # Clean up failed recording
                    if incident_id in self.shoplifting_recordings:
                        del self.shoplifting_recordings[incident_id]
        
        return vis_frame
    
    def _calculate_iou(self, bbox1, bbox2):
        """Calculate Intersection over Union between two bounding boxes"""
        try:
            x1_min, y1_min, x1_max, y1_max = bbox1[:4]
            x2_min, y2_min, x2_max, y2_max = bbox2[:4]
            
            # Calculate intersection area
            intersect_xmin = max(x1_min, x2_min)
            intersect_ymin = max(y1_min, y2_min)
            intersect_xmax = min(x1_max, x2_max)
            intersect_ymax = min(y1_max, y2_max)
            
            if intersect_xmax < intersect_xmin or intersect_ymax < intersect_ymin:
                return 0.0
            
            intersect_area = (intersect_xmax - intersect_xmin) * (intersect_ymax - intersect_ymin)
            
            # Calculate union area
            bbox1_area = (x1_max - x1_min) * (y1_max - y1_min)
            bbox2_area = (x2_max - x2_min) * (y2_max - y2_min)
            union_area = bbox1_area + bbox2_area - intersect_area
            
            if union_area == 0:
                return 0.0
            
            return intersect_area / union_area
        except Exception as e:
            return 0.0
    
    def _start_recording(self):
        """Start video recording"""
        try:
            from pathlib import Path
            import datetime
            
            # Create recordings directory
            recordings_dir = config.DATA_DIR / 'recordings'
            recordings_dir.mkdir(exist_ok=True)
            
            # Generate filename with timestamp
            timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"recording_{timestamp}.mp4"
            filepath = recordings_dir / filename
            
            # Get frame dimensions from current frame
            with self.frame_lock:
                if self.current_frame is not None:
                    h, w = self.current_frame.shape[:2]
                else:
                    h, w = 720, 1280  # Default
            
            # Initialize VideoWriter
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            self.video_writer = cv2.VideoWriter(str(filepath), fourcc, 30.0, (w, h))
            
            if not self.video_writer.isOpened():
                print("Error: Could not open video writer")
                self.video_writer = None
                return
            
            self.recording_start_time = time.time()
            self.current_recording_path = str(filepath)
            
            # Track people currently in frame
            current_people = set()
            for person_id in self.track_to_person.values():
                if not str(person_id).startswith("Track-"):
                    current_people.add(person_id)
            
            print(f"✓ Recording started: {filename}")
            print(f"  People in frame: {len(current_people)}")
        except Exception as e:
            print(f"Error starting recording: {e}")
            import traceback
            traceback.print_exc()
            self.video_writer = None
    
    def _stop_recording(self):
        """Stop video recording and save metadata"""
        try:
            if self.video_writer is not None:
                self.video_writer.release()
                self.video_writer = None
                
                if self.current_recording_path and self.recording_start_time:
                    # Get people who were in the recording
                    people_involved = set()
                    for person_id in self.track_to_person.values():
                        if not str(person_id).startswith("Track-"):
                            people_involved.add(person_id)
                    
                    # Save recording metadata
                    recording_meta = {
                        'path': self.current_recording_path,
                        'start_time': self.recording_start_time,
                        'end_time': time.time(),
                        'people_involved': list(people_involved),
                        'duration': time.time() - self.recording_start_time
                    }
                    self.recordings.append(recording_meta)
                    
                    # Also add to evidence files
                    self.evidence_files.append({
                        'type': 'recording',
                        'path': self.current_recording_path,
                        'timestamp': self.recording_start_time,
                        'person_ids': list(people_involved),
                        'incident_id': None,
                        'metadata': recording_meta
                    })
                    
                    print(f"✓ Recording stopped: {self.current_recording_path}")
                    print(f"  Duration: {recording_meta['duration']:.1f}s")
                    print(f"  People involved: {len(people_involved)}")
                
            self.current_recording_path = None
            self.recording_start_time = None
        except Exception as e:
            print(f"Error stopping recording: {e}")
            import traceback
            traceback.print_exc()
    
    def _start_shoplifting_recording(self, incident_id, frame):
        """Start auto-recording for a shoplifting incident (saves video clip automatically)"""
        try:
            from pathlib import Path
            import datetime
            
            # Create recordings directory
            recordings_dir = config.DATA_DIR / 'recordings'
            recordings_dir.mkdir(exist_ok=True)
            
            # Generate filename with incident ID
            timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"shoplifting_incident_{incident_id}_{timestamp}.mp4"
            filepath = recordings_dir / filename
            
            # Get frame dimensions
            h, w = frame.shape[:2]
            
            # Initialize VideoWriter
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            writer = cv2.VideoWriter(str(filepath), fourcc, 30.0, (w, h))
            
            if not writer.isOpened():
                print(f"Error: Could not open shoplifting recording writer for incident {incident_id}")
                return None
            
            # Write buffered frames first (last 3 seconds before detection)
            frames_written = 0
            if hasattr(self, 'shoplifting_recording_buffer'):
                for buffered_frame in self.shoplifting_recording_buffer:
                    writer.write(buffered_frame)
                    frames_written += 1
            
            # Store recording info
            if not hasattr(self, 'shoplifting_recordings'):
                self.shoplifting_recordings = {}
            self.shoplifting_recordings[incident_id] = {
                'writer': writer,
                'path': str(filepath),
                'start_time': time.time(),
                'frames': frames_written
            }
            
            print(f"✓ Auto-recording started for incident #{incident_id}: {filename}")
            return str(filepath)
        except Exception as e:
            print(f"Error starting shoplifting recording: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _stop_shoplifting_recording(self, incident_id):
        """Stop auto-recording for a shoplifting incident"""
        try:
            if not hasattr(self, 'shoplifting_recordings'):
                return
            
            if incident_id in self.shoplifting_recordings:
                recording_info = self.shoplifting_recordings[incident_id]
                writer = recording_info.get('writer')
                
                if writer is not None:
                    writer.release()
                
                # Update evidence file with video path
                for evidence in self.evidence_files:
                    if evidence.get('incident_id') == incident_id:
                        evidence['path'] = recording_info['path']
                        break
                
                print(f"✓ Auto-recording stopped for incident #{incident_id}: {recording_info['path']}")
                del self.shoplifting_recordings[incident_id]
        except Exception as e:
            print(f"Error stopping shoplifting recording: {e}")
            import traceback
            traceback.print_exc()
    
    def get_builtin_camera_index(self):
        """Get the index of the built-in Mac camera, explicitly excluding Continuity Camera"""
        import platform
        
        if platform.system() != 'Darwin':  # Not macOS
            return config.CAMERA_INDEX
        
        print("🔍 Using built-in Mac camera ONLY (SKIPPING Continuity Camera/iPhone)...")
        
        # On macOS, try indices in order: 1 (built-in), 2, then 0 (skip Continuity Camera if possible)
        # But if only index 0 works, use it
        preferred_indices = [1, 2, 0]  # Prefer 1 and 2, fallback to 0
        
        for idx in preferred_indices:
            print(f"  Testing camera index {idx}...")
            try:
                cap = cv2.VideoCapture(idx)
                if cap.isOpened():
                    ret, frame = cap.read()
                    cap.release()
                    if ret and frame is not None and frame.size > 0:
                        if idx == 0:
                            print(f"⚠ Using camera index {idx} (may be Continuity Camera)")
                            print(f"  To use built-in camera: Disable Continuity Camera in System Settings")
                        else:
                            print(f"✓ SUCCESS: Using built-in Mac camera at index {idx}")
                            print(f"  ✓ Continuity Camera/iPhone (index 0) is IGNORED")
                        import sys
                        sys.stdout.flush()
                        return idx
                    else:
                        print(f"  Index {idx} opened but couldn't read frame")
                else:
                    print(f"  Index {idx} failed to open")
            except Exception as e:
                print(f"  Index {idx} test failed: {e}")
        
        # Last resort: use index 0
        print(f"⚠ Using camera index 0 (may be Continuity Camera)")
        print("  If this is Continuity Camera, disable it in System Settings -> General -> AirDrop & Handoff")
        return 0
    
    def run_camera_loop(self):
        """Run camera/video processing loop in background thread"""
        if self.input_mode == 'video' and self.video_file_path:
            # Use video file
            print(f"[VIDEO] Opening video file: {self.video_file_path}")
            self.cap = cv2.VideoCapture(self.video_file_path)
            
            if not self.cap.isOpened():
                print(f"Error: Could not open video file {self.video_file_path}")
                error_frame = np.zeros((720, 1280, 3), dtype=np.uint8)
                cv2.rectangle(error_frame, (0, 0), (1280, 720), (20, 20, 20), -1)
                cv2.putText(error_frame, "Video File Error", (450, 350), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 68, 68), 2)
                cv2.putText(error_frame, "Could not open video file", (400, 400), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (150, 150, 150), 2)
                with self.frame_lock:
                    self.current_frame = error_frame
                return
            
            # Get video properties
            fps = self.cap.get(cv2.CAP_PROP_FPS) or 30
            width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH)) or 1280
            height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 720
            frame_count = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            print(f"✓ Video opened: {width}x{height} @ {fps:.1f}fps, {frame_count} frames")
        else:
            # Use webcam
            camera_index = self.current_camera_index
            print(f"[CAMERA] Opening camera at index {camera_index}...")
            print(f"   Current orientation: {self.camera_orientation}°")
            
            # Use default backend (will auto-select, but we're using index 1 to skip Continuity)
            self.cap = cv2.VideoCapture(camera_index)
        
        if not self.cap.isOpened():
            print(f"Error: Could not open camera {camera_index}")
            error_frame = np.zeros((720, 1280, 3), dtype=np.uint8)
            cv2.rectangle(error_frame, (0, 0), (1280, 720), (20, 20, 20), -1)
            cv2.circle(error_frame, (640, 250), 80, (68, 68, 68), -1)
            cv2.circle(error_frame, (640, 250), 80, (255, 68, 68), 3)
            cv2.putText(error_frame, "Camera Not Available", (400, 380), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 68, 68), 2)
            cv2.putText(error_frame, "Please check camera permissions", (350, 430), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (150, 150, 150), 2)
            with self.frame_lock:
                self.current_frame = error_frame
            return
        
        # Set camera properties
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        self.cap.set(cv2.CAP_PROP_FPS, 30)
        
        # Test frame read
        test_frame = None
        for attempt in range(10):
            ret, test_frame = self.cap.read()
            if ret and test_frame is not None and test_frame.size > 0:
                break
            time.sleep(0.2)
        
        if test_frame is None or test_frame.size == 0:
            print("Error: Could not read test frame from camera")
            error_frame = np.zeros((720, 1280, 3), dtype=np.uint8)
            cv2.rectangle(error_frame, (0, 0), (1280, 720), (20, 20, 20), -1)
            cv2.circle(error_frame, (640, 250), 80, (68, 68, 68), -1)
            cv2.circle(error_frame, (640, 250), 80, (255, 68, 68), 3)
            cv2.putText(error_frame, "Camera Read Error", (450, 380),
                       cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 68, 68), 2)
            cv2.putText(error_frame, "Check System Settings -> Privacy -> Camera", (350, 430),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (150, 150, 150), 2)
            with self.frame_lock:
                self.current_frame = error_frame
            return
        
        frame_height, frame_width = test_frame.shape[:2]
        print(f"✓ Camera started! Resolution: {frame_width}x{frame_height}")
        print("✓ Processing frames...")
        
        # Initialize with first frame
        with self.frame_lock:
            self.current_frame = test_frame.copy()
        
        frame_timeout = 0
        
        while True:
            ret, frame = self.cap.read()
            if not ret or frame is None:
                # Handle end of video file
                if self.input_mode == 'video' and self.video_file_path:
                    if self.video_loop:
                        # Loop video
                        self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        print("🔄 Video looped - restarting from beginning")
                        continue
                    else:
                        # End of video - show last frame
                        print("✓ Video playback completed")
                        time.sleep(0.033)
                        continue
                else:
                    # Camera error
                    frame_timeout += 1
                    if frame_timeout > 10:
                        print("Warning: Camera read failed, retrying...")
                        frame_timeout = 0
                        time.sleep(0.5)
                    else:
                        time.sleep(0.033)  # ~30fps
                continue
            
            frame_timeout = 0  # Reset on successful read
            
            # Ensure frame is valid
            if frame is None or frame.size == 0:
                continue
            
            try:
                # Process frame
                vis_frame = self.process_frame(frame)
                
                # Ensure processed frame is valid
                if vis_frame is None or vis_frame.size == 0:
                    vis_frame = frame.copy()
                
                # Make sure frame is in correct format (BGR, uint8)
                if vis_frame.dtype != np.uint8:
                    vis_frame = vis_frame.astype(np.uint8)
                
                # Ensure frame has valid dimensions
                if len(vis_frame.shape) != 3 or vis_frame.shape[2] != 3:
                    vis_frame = frame.copy()
                
                # Update current frame for streaming
                with self.frame_lock:
                    self.current_frame = vis_frame.copy()
            except Exception as e:
                print(f"Error processing frame: {e}")
                import traceback
                traceback.print_exc()
                # Use original frame if processing fails
                with self.frame_lock:
                    if frame is not None and frame.size > 0:
                        self.current_frame = frame.copy()
    
    def _restart_video_input(self):
        """Restart video input (camera or video file)"""
        # Release current capture
        if self.cap:
            try:
                self.cap.release()
            except:
                pass
            self.cap = None
        
        # Restart in new thread
        camera_thread = threading.Thread(target=self.run_camera_loop, daemon=True)
        camera_thread.start()
        time.sleep(1)  # Give it time to start
    
    def run(self):
        """Start the server"""
        # Start camera processing in background thread
        print("Starting camera thread...")
        camera_thread = threading.Thread(target=self.run_camera_loop, daemon=True)
        camera_thread.start()
        
        # Give camera thread time to initialize
        time.sleep(2)
        
        # Print network information
        try:
            from network_utils import print_network_info, get_local_ip
            print_network_info(port=self.port)
            
            local_ip = get_local_ip()
            if local_ip:
                print(f"🌐 Server running on http://{local_ip}:{self.port}")
                print(f"🌐 Also accessible via http://{self.host}:{self.port}")
            else:
                print(f"🌐 Server running on http://{self.host}:{self.port}")
        except ImportError:
            print(f"\nServer starting on http://{self.host}:{self.port}")
        
        print("\n📱 Access from browser:")
        print(f"   • Local: http://localhost:{self.port}")
        print(f"   • Network: http://<your-ip>:{self.port}")
        print("\n⚙️  Press Ctrl+C to stop\n")
        
        try:
            self.socketio.run(self.app, host=self.host, port=self.port, debug=False, allow_unsafe_werkzeug=True)
        except KeyboardInterrupt:
            print("\nShutting down...")
            if self.cap:
                self.cap.release()
            self.database.close()


def main():
    """Main entry point"""
    import sys
    
    host = '0.0.0.0'
    port = 5001  # Changed from 5000 to avoid macOS AirPlay conflict
    
    if len(sys.argv) > 1:
        port = int(sys.argv[1])
    if len(sys.argv) > 2:
        host = sys.argv[2]
    
    server = TrackingServer(host=host, port=port)
    server.run()


# Expose app for gunicorn
_server_instance = None

def get_app():
    """Get Flask app instance for gunicorn"""
    global _server_instance
    if _server_instance is None:
        _server_instance = TrackingServer(host='0.0.0.0', port=5001)
    return _server_instance.app

# For gunicorn: app = get_app()
app = None  # Will be set when server starts

if __name__ == "__main__":
    main()
else:
    # When imported by gunicorn, create app instance
    app = get_app()


