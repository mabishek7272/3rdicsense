#!/usr/bin/env python3
import pandas as pd
import cv2
import os
import random
from datetime import datetime, timedelta
import uuid

# CSV data
csv_data = """label_name,bbox_x,bbox_y,bbox_width,bbox_height,image_name,image_width,image_height
Patient loitering,642,70,205,272,Screenshot 2025-09-16 212628.png,1248,627
Patient loitering,766,61,182,220,Screenshot 2025-09-16 212647.png,1298,617
ward rounds missing,156,20,149,169,Screenshot 2025-09-16 213413.png,458,205
PPE violation - Hairnet missing,171,38,104,156,Screenshot 2025-09-16 213813.png,416,199
ward rounds missing,239,12,141,178,Screenshot 2025-09-16 213954.png,389,199
ward rounds missing,126,50,189,153,Screenshot 2025-09-16 214016.png,421,204
Patient loitering,113,95,116,147,Screenshot 2025-09-16 214142.png,249,244
Patient loitering,103,26,74,90,Screenshot 2025-09-16 214211.png,244,240
Patient loitering,1005,112,268,511,Screenshot 2025-09-16 214349.png,1805,627
ward rounds missing,128,30,155,173,Screenshot 2025-09-16 214518.png,417,203
ward rounds missing,159,60,136,146,Screenshot 2025-09-16 214639.png,431,206
Patient loitering,397,67,132,192,Screenshot 2025-09-16 214759.png,888,259
ward rounds missing,143,50,232,192,Screenshot 2025-09-16 214825.png,500,244
Patient loitering,66,4,96,64,Screenshot 2025-09-16 215149.png,582,294
Patient loitering,305,8,229,278,Screenshot 2025-09-16 215259.png,599,298
PPE violation - Hairnet missing,44,29,204,176,Screenshot 2025-09-16 215524.png,308,510
ward rounds missing,69,36,255,254,Screenshot 2025-09-16 231935.png,408,296
Patient loitering,31,68,129,178,Screenshot 2025-09-16 232224.png,605,300
Patient loitering,34,34,132,168,Screenshot 2025-09-16 232242.png,606,297
Patient loitering,356,76,118,198,Screenshot 2025-09-16 232255.png,603,296
Patient loitering,834,200,174,315,Screenshot 2025-09-16 234554.png,1297,613
PPE violation - Hairnet missing,95,518,422,527,Screenshot 2025-09-16 234637.png,585,1072
PPE violation - Hairnet missing,170,42,99,215,Screenshot 2025-09-17 003329.png,487,330
ward rounds missing,103,33,294,289,Screenshot 2025-09-17 003410.png,476,334
PPE violation - Hairnet missing,214,27,82,260,Screenshot 2025-09-17 003417.png,440,329
PPE violation - Hairnet missing,91,42,164,297,Screenshot 2025-09-17 003429.png,421,340"""

# Color mapping for different use cases
USECASE_COLORS = {
    'Patient loitering': (0, 255, 255),  # Yellow
    'ward rounds missing': (0, 0, 255),  # Red
    'PPE violation - Hairnet missing': (255, 0, 0),  # Blue
}

# Map to detection types
USECASE_MAPPING = {
    'Patient loitering': 'crowd-detection',
    'ward rounds missing': 'worker-time-tracking', 
    'PPE violation - Hairnet missing': 'restricted-area'
}

def process_annotations():
    """Process CSV annotations and create bounding box images"""
    
    # Parse CSV
    from io import StringIO
    df = pd.read_csv(StringIO(csv_data))
    
    source_dir = r"C:\Users\KAVIN KUMAR\Pictures\Screenshots"
    output_dir = "snapshots"
    os.makedirs(output_dir, exist_ok=True)
    
    processed_images = []
    
    for _, row in df.iterrows():
        image_path = os.path.join(source_dir, row['image_name'])
        
        if not os.path.exists(image_path):
            print(f"❌ Image not found: {image_path}")
            continue
            
        # Load image
        img = cv2.imread(image_path)
        if img is None:
            print(f"❌ Failed to load: {image_path}")
            continue
            
        # Get bounding box coordinates
        x, y, w, h = int(row['bbox_x']), int(row['bbox_y']), int(row['bbox_width']), int(row['bbox_height'])
        label = row['label_name']
        
        # Get color for this use case
        color = USECASE_COLORS.get(label, (0, 255, 0))
        
        # Draw bounding box
        cv2.rectangle(img, (x, y), (x + w, y + h), color, 3)
        
        # Add label background
        label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)[0]
        cv2.rectangle(img, (x, y - label_size[1] - 10), (x + label_size[0], y), color, -1)
        
        # Add label text
        cv2.putText(img, label, (x, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        # Generate new filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        detection_id = str(uuid.uuid4())[:8]
        new_filename = f"{USECASE_MAPPING[label]}_{timestamp}_{detection_id}.jpg"
        output_path = os.path.join(output_dir, new_filename)
        
        # Save annotated image
        cv2.imwrite(output_path, img)
        
        processed_images.append({
            'filename': new_filename,
            'label': label,
            'usecase': USECASE_MAPPING[label],
            'bbox': {'x': x, 'y': y, 'w': w, 'h': h},
            'confidence': random.uniform(0.75, 0.95),
            'camera_id': f"camera_{random.randint(1000, 9999)}"
        })
        
        print(f"✅ Processed: {new_filename}")
    
    return processed_images

def main():
    """Main processing function"""
    print("🚀 Starting annotation processing...")
    
    # Process images and create bounding boxes
    processed_images = process_annotations()
    print(f"📸 Processed {len(processed_images)} images")
    
    return processed_images

if __name__ == "__main__":
    main()