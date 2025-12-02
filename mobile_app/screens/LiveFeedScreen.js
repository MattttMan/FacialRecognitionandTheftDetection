import React, { useState, useEffect } from 'react';
import {
  View,
  StyleSheet,
  Text,
  TouchableOpacity,
  ScrollView,
  SafeAreaView,
  StatusBar,
  Dimensions,
} from 'react-native';
import CameraFeedDirect from '../CameraFeedDirect';
import SurveillanceAPI from '../api/SurveillanceAPI';

const { width, height } = Dimensions.get('window');

const LiveFeedScreen = ({ navigation }) => {
  const [cameras, setCameras] = useState([]);
  const [selectedCamera, setSelectedCamera] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    loadCameras();
  }, []);

  const loadCameras = async () => {
    try {
      await SurveillanceAPI.initialize();
      
      // Try to get list of cameras
      try {
        const cameraList = await SurveillanceAPI.getCameras();
        if (cameraList && cameraList.length > 0) {
          setCameras(cameraList);
        } else {
          // Fallback: use default camera
          setCameras([{ id: 0, name: 'Main Camera' }]);
        }
      } catch (err) {
        // Fallback: use default camera
        setCameras([{ id: 0, name: 'Main Camera' }]);
      }
      
      setLoading(false);
    } catch (err) {
      console.error('Error loading cameras:', err);
      setError('Failed to load cameras');
      setLoading(false);
    }
  };

  const handleCameraError = (err) => {
    console.error('Camera feed error:', err);
    setError('Camera feed unavailable');
  };

  return (
    <SafeAreaView style={styles.container}>
      <StatusBar barStyle="light-content" />
      
      {/* Header */}
      <View style={styles.header}>
        <TouchableOpacity 
          onPress={() => navigation.goBack()}
          style={styles.backButton}
        >
          <Text style={styles.backButtonText}>← Back</Text>
        </TouchableOpacity>
        <Text style={styles.title}>Live Camera Feed</Text>
        <View style={styles.placeholder} />
      </View>

      {/* Camera Selector */}
      {cameras.length > 1 && (
        <ScrollView 
          horizontal 
          style={styles.cameraSelector}
          showsHorizontalScrollIndicator={false}
        >
          {cameras.map((camera) => (
            <TouchableOpacity
              key={camera.id}
              style={[
                styles.cameraButton,
                selectedCamera === camera.id && styles.cameraButtonActive,
              ]}
              onPress={() => setSelectedCamera(camera.id)}
            >
              <Text
                style={[
                  styles.cameraButtonText,
                  selectedCamera === camera.id && styles.cameraButtonTextActive,
                ]}
              >
                {camera.name || `Camera ${camera.id}`}
              </Text>
            </TouchableOpacity>
          ))}
        </ScrollView>
      )}

      {/* Camera Feed */}
      <View style={styles.feedContainer}>
        {loading ? (
          <View style={styles.centerContainer}>
            <Text style={styles.loadingText}>Loading cameras...</Text>
          </View>
        ) : error ? (
          <View style={styles.centerContainer}>
            <Text style={styles.errorText}>⚠️ {error}</Text>
            <TouchableOpacity
              style={styles.retryButton}
              onPress={loadCameras}
            >
              <Text style={styles.retryButtonText}>Retry</Text>
            </TouchableOpacity>
          </View>
        ) : (
          <CameraFeedDirect
            cameraId={selectedCamera}
            refreshInterval={100} // Refresh every 100ms for smooth video (~10fps)
            onError={handleCameraError}
          />
        )}
      </View>

      {/* Info Bar */}
      <View style={styles.infoBar}>
        <Text style={styles.infoText}>
          Camera {selectedCamera} • Live Feed
        </Text>
      </View>
    </SafeAreaView>
  );
};

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0f0f1a',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingVertical: 12,
    backgroundColor: '#1a1a2e',
    borderBottomWidth: 1,
    borderBottomColor: '#00f5ff33',
  },
  backButton: {
    padding: 8,
  },
  backButtonText: {
    color: '#00f5ff',
    fontSize: 16,
    fontWeight: '600',
  },
  title: {
    color: '#fff',
    fontSize: 18,
    fontWeight: '700',
    flex: 1,
    textAlign: 'center',
  },
  placeholder: {
    width: 60,
  },
  cameraSelector: {
    backgroundColor: '#1a1a2e',
    paddingVertical: 8,
    borderBottomWidth: 1,
    borderBottomColor: '#00f5ff22',
  },
  cameraButton: {
    paddingHorizontal: 16,
    paddingVertical: 8,
    marginHorizontal: 4,
    borderRadius: 8,
    backgroundColor: 'rgba(255, 255, 255, 0.1)',
  },
  cameraButtonActive: {
    backgroundColor: '#00f5ff',
  },
  cameraButtonText: {
    color: '#fff',
    fontSize: 14,
    fontWeight: '600',
  },
  cameraButtonTextActive: {
    color: '#000',
  },
  feedContainer: {
    flex: 1,
    backgroundColor: '#000',
  },
  centerContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
  },
  loadingText: {
    color: '#00f5ff',
    fontSize: 16,
  },
  errorText: {
    color: '#FF3B30',
    fontSize: 16,
    fontWeight: '600',
    textAlign: 'center',
    marginBottom: 20,
  },
  retryButton: {
    backgroundColor: '#00f5ff',
    paddingHorizontal: 24,
    paddingVertical: 12,
    borderRadius: 8,
  },
  retryButtonText: {
    color: '#000',
    fontSize: 14,
    fontWeight: '700',
  },
  infoBar: {
    backgroundColor: '#1a1a2e',
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderTopWidth: 1,
    borderTopColor: '#00f5ff22',
  },
  infoText: {
    color: '#8e8e93',
    fontSize: 12,
    textAlign: 'center',
  },
});

export default LiveFeedScreen;
