import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/foundation.dart';
import 'api_service.dart';

class NotificationService {
  final ApiService _apiService;
  FirebaseMessaging? _fcm;

  NotificationService(this._apiService);

  Future<void> initialize() async {
    try {
      _fcm = FirebaseMessaging.instance;
      // Request permissions
      NotificationSettings settings = await _fcm!.requestPermission(
        alert: true,
        badge: true,
        sound: true,
      );

      if (settings.authorizationStatus == AuthorizationStatus.authorized) {
        if (kDebugMode) {
          print('User granted permission');
        }

        // Get token
        String? token = await _fcm?.getToken();
        if (token != null) {
          await _registerToken(token);
        }

        // Listen to token refreshes
        _fcm?.onTokenRefresh.listen(_registerToken);

        // Handle foreground messages
        FirebaseMessaging.onMessage.listen((RemoteMessage message) {
          if (kDebugMode) {
            print('Received foreground message: ${message.notification?.title}');
          }
          // TODO: Use local_notifications to show a heads-up alert
        });

        // Handle interaction when app is in background or terminated
        FirebaseMessaging.onMessageOpenedApp.listen((RemoteMessage message) {
          if (kDebugMode) {
            print('Notification clicked while in background: ${message.data}');
          }
        });
      }
    } catch (e) {
      if (kDebugMode) {
        print('Firebase Notification Error: $e');
      }
    }
  }

  Future<void> _registerToken(String token) async {
    try {
      await _apiService.post('/notifications/fcm/register', {
        'fcm_token': token,
        'platform': defaultTargetPlatform == TargetPlatform.iOS ? 'ios' : 'android',
      });
      if (kDebugMode) {
        print('FCM Token registered with backend: ${token.substring(0, 10)}...');
      }
    } catch (e) {
      if (kDebugMode) {
        print('Failed to register FCM token: $e');
      }
    }
  }
}
