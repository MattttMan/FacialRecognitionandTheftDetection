import axios from 'axios';
import AsyncStorage from '@react-native-async-storage/async-storage';

class SurveillanceAPI {
  constructor() {
    this.serverUrl = null;
    this.accessKey = null;
  }

  async initialize() {
    this.serverUrl = await AsyncStorage.getItem('serverUrl');
    this.accessKey = await AsyncStorage.getItem('accessKey');
    
    if (!this.serverUrl || !this.accessKey) {
      throw new Error('Not authenticated. Please scan QR code first.');
    }
  }

  // ============================================
  // VIDEO FEEDS
  // ============================================
  
  /**
   * Get main video feed URL (MJPEG stream)
   * @param {number} cameraId - Camera ID (default: 0 for main feed)
   * @returns {string} Video feed URL
   */
  getVideoStreamUrl(cameraId = 0) {
    if (!this.serverUrl) {
      throw new Error('Server URL not initialized');
    }
    
    // Main video feed endpoint
    if (cameraId === 0) {
      return `${this.serverUrl}/video_feed?access_key=${this.accessKey}`;
    }
    
    // Individual camera stream
    return `${this.serverUrl}/api/camera/stream/${cameraId}?access_key=${this.accessKey}`;
  }

  /**
   * Get main video feed URL (alternative method)
   * @returns {string} Video feed URL
   */
  getMainVideoFeedUrl() {
    return this.getVideoStreamUrl(0);
  }

  // ============================================
  // AUTHENTICATION
  // ============================================
  
  async validateAccess(accessKey) {
    const response = await axios.get(`${this.serverUrl}/api/validate_access`, {
      params: { access_key: accessKey }
    });
    return response.data;
  }

  // ============================================
  // STORE INFORMATION
  // ============================================
  
  async getStoreInfo() {
    const response = await axios.get(`${this.serverUrl}/api/store/info`, {
      params: { access_key: this.accessKey }
    });
    return response.data;
  }

  // ============================================
  // PEOPLE / PROFILES
  // ============================================
  
  async getAllPersons() {
    const response = await axios.get(`${this.serverUrl}/api/persons`, {
      params: { access_key: this.accessKey }
    });
    return response.data.persons;
  }

  async getPersonDetails(personId) {
    const response = await axios.get(
      `${this.serverUrl}/api/person/${personId}`,
      { params: { access_key: this.accessKey } }
    );
    return response.data;
  }

  async getPersonFaceImage(personId) {
    return `${this.serverUrl}/face/${personId}?access_key=${this.accessKey}`;
  }

  // ============================================
  // LIVE STATISTICS
  // ============================================
  
  async getSystemStats() {
    const response = await axios.get(`${this.serverUrl}/stats`, {
      params: { access_key: this.accessKey }
    });
    return response.data;
  }

  async getCurrentTracks() {
    const response = await axios.get(`${this.serverUrl}/get_tracks`, {
      params: { access_key: this.accessKey }
    });
    return response.data.tracks;
  }

  // ============================================
  // NOTIFICATIONS / EVENTS
  // ============================================
  
  async getNotifications() {
    const response = await axios.get(`${this.serverUrl}/get_notifications`, {
      params: { access_key: this.accessKey }
    });
    return response.data.notifications;
  }

  // ============================================
  // SHOPLIFTING / ALERTS
  // ============================================
  
  async getShopliftingStatus() {
    const response = await axios.get(`${this.serverUrl}/get_shoplifting_status`, {
      params: { access_key: this.accessKey }
    });
    return response.data;
  }

  async getRecentAlerts() {
    const status = await this.getShopliftingStatus();
    return status.recent_alerts || [];
  }

  // ============================================
  // CAMERAS
  // ============================================
  
  async getCameras() {
    try {
      const response = await axios.get(`${this.serverUrl}/api/store/cameras`, {
        params: { access_key: this.accessKey }
      });
      return response.data.cameras || [];
    } catch (error) {
      // Fallback: return default camera
      return [{ id: 0, name: 'Main Camera' }];
    }
  }

  // ============================================
  // EVIDENCE / RECORDINGS
  // ============================================
  
  async getEvidenceList() {
    const response = await axios.get(`${this.serverUrl}/api/evidence/list`, {
      params: { access_key: this.accessKey }
    });
    return response.data.evidence;
  }

  getEvidenceVideoUrl(incidentId) {
    return `${this.serverUrl}/api/evidence/video/${incidentId}?access_key=${this.accessKey}`;
  }
}

export default new SurveillanceAPI();
