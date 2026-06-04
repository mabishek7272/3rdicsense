import 'package:flutter/material.dart';
import '../services/api_service.dart';
import '../models/camera.dart';
import 'package:dio/dio.dart';

class CameraViewModel extends ChangeNotifier {
  final ApiService _apiService;

  List<Camera> _cameras = [];
  bool _isLoading = false;
  String? _errorMessage;

  List<Camera> get cameras => _cameras;
  bool get isLoading => _isLoading;
  String? get errorMessage => _errorMessage;

  CameraViewModel(this._apiService);

  Future<void> fetchCameras() async {
    _isLoading = true;
    _errorMessage = null;
    notifyListeners();

    try {
      final response = await _apiService.get('/user/cameras');
      
      if (response.data is Map && response.data['cameras'] != null) {
        final List<dynamic> cameraList = response.data['cameras'];
        _cameras = cameraList.map((json) => Camera.fromJson(json)).toList();
      } else {
        _errorMessage = 'Unexpected data format from server.';
      }
    } on DioException catch (e) {
      _errorMessage = e.response?.data['detail'] ?? 'Failed to fetch cameras. Please check your connection.';
    } catch (e) {
      _errorMessage = 'An unexpected error occurred while fetching cameras.';
      print('Camera Fetch Error: $e');
    }

    _isLoading = false;
    notifyListeners();
  }

  void clearCameras() {
    _cameras = [];
    notifyListeners();
  }
}
