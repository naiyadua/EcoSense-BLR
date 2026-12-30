
import os
import numpy as np
import tensorflow as tf
from PIL import Image

MODEL_PATH = os.path.join(
    os.path.dirname(__file__),
    "models",
    "ecosense_waste_classifier.keras"
)

CLASS_NAMES = [
    "cardboard",
    "glass",
    "metal",
    "paper",
    "plastic",
    "trash"
]

# Load original trained model
loaded_model = tf.keras.models.load_model(
    MODEL_PATH,
    compile=False,
    safe_mode=False
)

# Bypass the problematic Lambda layer
base_model = loaded_model.layers[1]

x = base_model.output
x = loaded_model.layers[2](x)
x = loaded_model.layers[3](x)
output = loaded_model.layers[4](x)

model = tf.keras.Model(
    inputs=base_model.input,
    outputs=output
)

def classify_waste(image_file):

    image = Image.open(image_file).convert("RGB")
    image = image.resize((224, 224))

    image_array = np.array(image, dtype=np.float32)

    # MobileNetV2 preprocessing
    image_array = image_array / 127.5 - 1.0

    image_array = np.expand_dims(image_array, axis=0)

    predictions = model.predict(image_array, verbose=0)[0]

    predicted_index = int(np.argmax(predictions))
    confidence = float(predictions[predicted_index])

    return {
        "category": CLASS_NAMES[predicted_index],
        "confidence": round(confidence * 100, 2),
        "status": (
            "Accepted" if confidence >= 0.60
            else "Low confidence - manual checking required"
        )
    }
