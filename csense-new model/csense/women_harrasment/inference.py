#==============================================================
# MODEL INFERENCE: Test trained model on new videos
#==============================================================

import os
import numpy as np
import cv2
import tensorflow as tf
from tensorflow import keras
from pathlib import Path
import matplotlib.pyplot as plt

print("=" * 80)
print("🎬 CNN-LSTM MODEL INFERENCE")
print("Test on new harassment videos")
print("=" * 80)

# ==================== CONFIG ====================
MODEL_PATH = "/content/drive/MyDrive/harassment_detection/models/scvd_cnn_lstm_v2.h5"
SEQUENCE_LENGTH = 15
FRAME_HEIGHT = 160
FRAME_WIDTH = 160
DECISION_THRESHOLD = 0.7  # Adjust based on your needs
# ===============================================

class ModelInference:
    def __init__(self, model_path):
        """Load trained model"""
        print(f"\n📦 Loading model from {model_path}...")
        
        if not os.path.exists(model_path):
            print(f"❌ Model not found at {model_path}")
            print(f"   Available files: {os.listdir('models') if os.path.exists('models') else 'No models folder'}")
            self.model = None
        else:
            self.model = keras.models.load_model(model_path)
            print(f"✅ Model loaded successfully")
            print(f"   Model input shape: {self.model.input_shape}")
    
    def extract_frames(self, video_path, sample_rate=6):
        """Extract frames from video"""
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                print(f"  ❌ Cannot open video: {video_path}")
                return None
            
            frames = []
            frame_count = 0
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            
            print(f"    📹 Video: {total_frames} frames @ {fps:.1f} FPS")
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                if frame_count % sample_rate == 0:
                    frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))
                    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    frames.append(frame)
                    
                    if len(frames) == SEQUENCE_LENGTH:
                        break
                
                frame_count += 1
            
            cap.release()
            
            if len(frames) == 0:
                print(f"    ❌ No frames extracted")
                return None
            
            # Pad if needed
            while len(frames) < SEQUENCE_LENGTH:
                frames.append(frames[-1])
            
            frames = np.array(frames, dtype="float32")
            frames = (frames / 127.5) - 1.0
            
            print(f"    ✅ Extracted {len(frames)} frames")
            return frames
        
        except Exception as e:
            print(f"  ❌ Error: {str(e)}")
            return None
    
    def predict_with_visualization(self, video_path, output_path=None, threshold=DECISION_THRESHOLD):
        """Predict and create annotated output video"""
        print(f"\n🎥 Processing: {os.path.basename(video_path)}")
        
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                print(f"  ❌ Cannot open video")
                return None
            
            # Get video properties
            fps = cap.get(cv2.CAP_PROP_FPS)
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            print(f"    📹 {width}x{height} @ {fps:.1f} FPS ({total_frames} frames)")
            
            # Extract frames for prediction
            frames_for_model = []
            all_frames = []
            frame_count = 0
            sample_rate = 6
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                all_frames.append(frame)
                
                if frame_count % sample_rate == 0:
                    frame_resized = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))
                    frame_rgb = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2RGB)
                    frames_for_model.append(frame_rgb)
                    
                    if len(frames_for_model) == SEQUENCE_LENGTH:
                        break
                
                frame_count += 1
            
            cap.release()
            
            if len(frames_for_model) == 0:
                print(f"    ❌ No frames extracted")
                return None
            
            # Pad frames if needed
            while len(frames_for_model) < SEQUENCE_LENGTH:
                frames_for_model.append(frames_for_model[-1])
            
            # Predict
            frames_array = np.array(frames_for_model, dtype="float32")
            frames_array = (frames_array / 127.5) - 1.0
            frames_array = np.expand_dims(frames_array, axis=0)
            
            prediction = self.model.predict(frames_array, verbose=0)[0][0]
            label = "HARASSMENT" if prediction >= threshold else "NORMAL"
            confidence = prediction if prediction >= threshold else 1 - prediction
            
            print(f"    ✅ Prediction: {label} (confidence: {confidence:.4f})")
            
            # Create output video with annotations
            if output_path is None:
                base_name = os.path.splitext(os.path.basename(video_path))[0]
                output_path = f"output_{base_name}_annotated.mp4"
            
            print(f"    🎬 Creating annotated video: {output_path}")
            
            # Video writer
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
            
            # Annotation colors
            color_harassment = (0, 0, 255)  # Red
            color_normal = (0, 255, 0)      # Green
            color_text = (255, 255, 255)    # White
            
            label_color = color_harassment if label == "HARASSMENT" else color_normal
            
            # Add annotations to all frames
            for frame_idx, frame in enumerate(all_frames):
                annotated = frame.copy()
                
                # Draw border
                cv2.rectangle(annotated, (5, 5), (width-5, height-5), label_color, 3)
                
                # Add text background
                font = cv2.FONT_HERSHEY_SIMPLEX
                font_scale = 1.2
                thickness = 2
                
                # Main label
                label_text = f"{label}: {confidence:.2%}"
                text_size = cv2.getTextSize(label_text, font, font_scale, thickness)[0]
                text_x = 20
                text_y = 50
                
                # Background for text
                cv2.rectangle(annotated, 
                            (text_x - 10, text_y - text_size[1] - 10),
                            (text_x + text_size[0] + 10, text_y + 10),
                            label_color, -1)
                
                # Text
                cv2.putText(annotated, label_text, (text_x, text_y),
                          font, font_scale, color_text, thickness)
                
                # Frame counter
                frame_text = f"Frame: {frame_idx+1}/{len(all_frames)}"
                cv2.putText(annotated, frame_text, (20, height - 20),
                          font, 0.8, color_text, 2)
                
                # Prediction probability bar
                bar_width = int((width - 40) * prediction)
                bar_height = 30
                bar_y = height - 70
                
                cv2.rectangle(annotated, (20, bar_y), (width - 20, bar_y + bar_height),
                            (100, 100, 100), -1)
                cv2.rectangle(annotated, (20, bar_y), (20 + bar_width, bar_y + bar_height),
                            label_color, -1)
                
                cv2.putText(annotated, f"Harassment Score: {prediction:.4f}",
                          (20, bar_y + bar_height + 25),
                          font, 0.7, color_text, 1)
                
                out.write(annotated)
            
            out.release()
            
            print(f"    ✅ Output video saved: {output_path}")
            
            return {
                'video': os.path.basename(video_path),
                'output': output_path,
                'probability': float(prediction),
                'label': label,
                'confidence': float(confidence),
                'threshold': threshold,
                'frames': len(all_frames)
            }
        
        except Exception as e:
            print(f"  ❌ Error processing video: {str(e)}")
            return None
    
    def predict_batch(self, video_folder, threshold=DECISION_THRESHOLD):
        """Predict on all videos in a folder"""
        results = []
        
        print(f"\n📂 Scanning folder: {video_folder}")
        videos = [v for v in os.listdir(video_folder) 
                 if v.endswith((".mp4", ".avi", ".mov", ".mkv"))]
        
        print(f"   Found {len(videos)} video(s)")
        
        for idx, video_file in enumerate(videos, 1):
            print(f"\n[{idx}/{len(videos)}]", end=" ")
            video_path = os.path.join(video_folder, video_file)
            result = self.predict(video_path, threshold)
            if result:
                results.append(result)
        
        return results
    
    def print_results(self, results):
        """Print formatted results"""
        if not results:
            print("\n❌ No results to display")
            return
        
        print("\n" + "=" * 80)
        print("📊 INFERENCE RESULTS")
        print("=" * 80)
        
        print(f"\n{'Video':<40} | {'Label':<12} | {'Confidence':<12} | {'Probability':<12}")
        print("-" * 80)
        
        harassment_count = 0
        normal_count = 0
        
        for result in results:
            video = result['video'][:35].ljust(35)
            label = result['label'].ljust(10)
            confidence = f"{result['confidence']:.4f}".ljust(10)
            probability = f"{result['probability']:.4f}".ljust(10)
            
            # Color based on label
            if result['label'] == 'HARASSMENT':
                print(f"🚨 {video} | {label} | {confidence} | {probability}")
                harassment_count += 1
            else:
                print(f"✅ {video} | {label} | {confidence} | {probability}")
                normal_count += 1
        
        print("-" * 80)
        print(f"\n📈 SUMMARY:")
        print(f"  Total videos: {len(results)}")
        print(f"  Harassment detected: {harassment_count} ({100*harassment_count/len(results):.1f}%)")
        print(f"  Normal behavior: {normal_count} ({100*normal_count/len(results):.1f}%)")
        print(f"  Decision threshold: {results[0]['threshold']:.3f}")
    
    def visualize_predictions(self, results, save_path="inference_results.png"):
        """Visualize results as chart"""
        if not results:
            return
        
        fig, axes = plt.subplots(1, 2, figsize=(14, 5))
        
        # Bar chart: Individual predictions
        ax = axes[0]
        labels = [r['label'] for r in results]
        probs = [r['probability'] for r in results]
        colors = ['red' if l == 'HARASSMENT' else 'green' for l in labels]
        
        x_pos = np.arange(len(results))
        ax.bar(x_pos, probs, color=colors, alpha=0.7)
        ax.axhline(y=results[0]['threshold'], color='black', linestyle='--', 
                  label=f"Threshold: {results[0]['threshold']:.3f}")
        ax.set_ylabel('Harassment Probability')
        ax.set_title('Individual Video Predictions')
        ax.set_xticks(x_pos)
        ax.set_xticklabels([f"V{i}" for i in range(len(results))], rotation=0)
        ax.legend()
        ax.grid(alpha=0.3)
        
        # Pie chart: Summary
        ax = axes[1]
        harassment = sum(1 for r in results if r['label'] == 'HARASSMENT')
        normal = len(results) - harassment
        
        labels_pie = [f'Harassment\n({harassment})', f'Normal\n({normal})']
        sizes = [harassment, normal]
        colors_pie = ['red', 'green']
        
        ax.pie(sizes, labels=labels_pie, colors=colors_pie, autopct='%1.1f%%',
              startangle=90, textprops={'fontsize': 12})
        ax.set_title('Overall Classification')
        
        plt.tight_layout()
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        print(f"\n✓ Visualization saved: {save_path}")
        plt.show()


# ==================== USAGE EXAMPLES ====================

def main():
    """Main inference pipeline"""
    
    # Load model
    detector = ModelInference(MODEL_PATH)
    
    if detector.model is None:
        print("\n❌ Cannot proceed without model")
        return
    
    # Create output directory
    os.makedirs("inference_outputs", exist_ok=True)
    
    # ====== OPTION 1: Single Video with Output ======
    print("\n" + "=" * 80)
    print("OPTION 1: Single Video Test (with Output)")
    print("=" * 80)
    
    test_video = "/v093_converted.mp4"  # Change to your video
    
    if os.path.exists(test_video):
        result = detector.predict_with_visualization(test_video, 
                                                     output_path="inference_outputs/output_annotated.mp4")
        if result:
            print(f"\n📊 RESULT:")
            print(f"  Input: {result['video']}")
            print(f"  Output: {result['output']}")
            print(f"  Label: {result['label']}")
            print(f"  Probability: {result['probability']:.4f}")
            print(f"  Confidence: {result['confidence']:.4f}")
            
            if result['probability'] > 0.7:
                print("\n🚨 HIGH RISK - HARASSMENT DETECTED")
            elif result['probability'] > 0.5:
                print("\n⚠️ MEDIUM RISK - Review recommended")
            else:
                print("\n✅ Normal behavior detected")
            
            print(f"\n📥 Download: {result['output']}")
    else:
        print(f"\n⚠️ Test video not found: {test_video}")
        print("   Upload a video and update the path above")
    
    # ====== OPTION 2: Batch Processing ======
    print("\n" + "=" * 80)
    print("OPTION 2: Batch Processing (Folder)")
    print("=" * 80)
    
    test_folder = "test_videos"
    
    if os.path.exists(test_folder):
        results = []
        videos = [v for v in os.listdir(test_folder) 
                 if v.endswith((".mp4", ".avi", ".mov", ".mkv"))]
        
        print(f"\n📂 Found {len(videos)} video(s) in {test_folder}")
        
        for idx, video_file in enumerate(videos, 1):
            print(f"\n[{idx}/{len(videos)}]", end=" ")
            video_path = os.path.join(test_folder, video_file)
            base_name = os.path.splitext(video_file)[0]
            output_path = f"inference_outputs/output_{base_name}_annotated.mp4"
            
            result = detector.predict_with_visualization(video_path, output_path)
            if result:
                results.append(result)
        
        if results:
            detector.print_results(results)
            
            print("\n" + "=" * 80)
            print("📥 OUTPUT FILES")
            print("=" * 80)
            for result in results:
                status = "🚨 HARASSMENT" if result['label'] == "HARASSMENT" else "✅ NORMAL"
                print(f"{status} | {result['output']}")
            
            detector.visualize_predictions(results, 
                                          save_path="inference_outputs/summary_chart.png")
    else:
        print(f"\n⚠️ Test folder not found: {test_folder}")
        print("   Create folder with videos and update path")
    
    print("\n" + "=" * 80)
    print("✅ Inference Complete")
    print("=" * 80)
    print(f"\n📁 All outputs saved to: inference_outputs/")
    print("   Download annotated videos and summary chart")
    print("\n💡 To adjust sensitivity:")
    print("   Change DECISION_THRESHOLD:")
    print("   - 0.3: Very sensitive")
    print("   - 0.5: Balanced")
    print("   - 0.7: Conservative")


if __name__ == "__main__":
    main()