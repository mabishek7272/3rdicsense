class Camera {
  final String id;
  final String name;
  final String rtspUrl;
  final String status;
  final String detectionType;
  final String location;
  final String? ipAddress;
  final String? brand;
  final String? model;

  Camera({
    required this.id,
    required this.name,
    required this.rtspUrl,
    required this.status,
    required this.detectionType,
    required this.location,
    this.ipAddress,
    this.brand,
    this.model,
  });

  factory Camera.fromJson(Map<String, dynamic> json) {
    return Camera(
      id: json['id'] ?? json['_id'] ?? '',
      name: json['name'] ?? 'Unknown Camera',
      rtspUrl: json['rtsp_url'] ?? '',
      status: json['status'] ?? 'offline',
      detectionType: json['detection_type'] ?? 'none',
      location: json['location'] ?? '',
      ipAddress: json['ip_address'],
      brand: json['brand'],
      model: json['model'],
    );
  }
}
