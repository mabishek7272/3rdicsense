import 'package:flutter/material.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:provider/provider.dart';

import 'services/api_service.dart';
import 'services/auth_service.dart';
import 'viewmodels/auth_viewmodel.dart';
import 'viewmodels/camera_viewmodel.dart';
import 'services/notification_service.dart';
import 'views/login_screen.dart';
import 'views/dashboard_screen.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  
  // Base Services Initialization
  final authService = AuthService();
  final apiService = ApiService(authService);
  final notificationService = NotificationService(apiService);

  // Start the app immediately to avoid being stuck on the logo
  runApp(
    MultiProvider(
      providers: [
        ChangeNotifierProvider(
          create: (_) => AuthViewModel(apiService, authService),
        ),
        ChangeNotifierProvider(
          create: (_) => CameraViewModel(apiService),
        ),
      ],
      child: const CSenseApp(),
    ),
  );

  // Initialize Firebase and Notifications in the background after startup
  _initializeBackgroundServices(notificationService);
}

Future<void> _initializeBackgroundServices(NotificationService notificationService) async {
  try {
    // Small delay to ensure the UI has started rendering the first frame
    await Future.delayed(const Duration(milliseconds: 500));
    
    // Initialize Firebase
    await Firebase.initializeApp();
    
    // Initialize Notification Service (fetching FCM token, requesting permissions)
    await notificationService.initialize();
    
    debugPrint('✅ Background services (Firebase/FCM) initialized successfully.');
  } catch (e) {
    debugPrint('⚠️ Firebase/Notification initialization deferred (expected if config is missing): $e');
  }
}

class CSenseApp extends StatelessWidget {
  const CSenseApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'C.S.E.N.S.E Mobile',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        brightness: Brightness.dark,
        primaryColor: const Color(0xFF3B82F6), // blue-500
        scaffoldBackgroundColor: const Color(0xFF030712), // gray-950
        appBarTheme: const AppBarTheme(
          backgroundColor: Color(0xFF030712),
          elevation: 0,
          centerTitle: true,
          iconTheme: IconThemeData(color: Colors.white),
          titleTextStyle: TextStyle(
            color: Colors.white,
            fontSize: 20,
            fontWeight: FontWeight.bold,
            letterSpacing: 1.5,
          ),
        ),
        textTheme: const TextTheme(
          displayLarge: TextStyle(color: Colors.white, fontWeight: FontWeight.bold),
          bodyLarge: TextStyle(color: Colors.white),
          bodyMedium: TextStyle(color: Colors.white70),
        ),
        colorScheme: const ColorScheme.dark(
          primary: Color(0xFF3B82F6),
          secondary: Color(0xFF8B5CF6), // purple-500
          surface: Color(0xFF111827),
          error: Color(0xFFEF4444),
        ),
      ),
      home: Consumer<AuthViewModel>(
        builder: (context, authViewModel, child) {
          if (authViewModel.isAuthenticated) {
            return const DashboardScreen();
          } else {
            return const LoginScreen();
          }
        },
      ),
    );
  }
}
