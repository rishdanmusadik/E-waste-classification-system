"""Original MobileNetV2 training workflow. Run only if retraining intentionally."""
from pathlib import Path
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras import layers, models

BASE = Path(__file__).resolve().parent
DATASET = BASE.parent / "dataset"
CLASSES = ["Battery", "Keyboard", "Microwave", "Mobile", "Mouse", "PCB",
           "Player", "Printer", "Television", "Washing Machine"]
IMG_SIZE = (224, 224)
BATCH_SIZE = 32

def main():
    for split in ("train", "val", "test"):
        folders = {p.name for p in (DATASET / split).iterdir() if p.is_dir()}
        if folders != set(CLASSES):
            raise ValueError(f"Class folders in {split} do not match the expected labels.")
    train_gen = ImageDataGenerator(rescale=1./255, rotation_range=20,
                                   zoom_range=0.2, horizontal_flip=True)
    eval_gen = ImageDataGenerator(rescale=1./255)
    args = dict(target_size=IMG_SIZE, batch_size=BATCH_SIZE,
                classes=CLASSES, class_mode="categorical")
    train = train_gen.flow_from_directory(DATASET / "train", **args)
    val = eval_gen.flow_from_directory(DATASET / "val", shuffle=False, **args)
    test = eval_gen.flow_from_directory(DATASET / "test", shuffle=False, **args)
    base = MobileNetV2(input_shape=(224, 224, 3), include_top=False, weights="imagenet")
    base.trainable = False
    model = models.Sequential([base, layers.GlobalAveragePooling2D(),
                               layers.Dense(256, activation="relu"), layers.Dropout(0.4),
                               layers.Dense(len(CLASSES), activation="softmax")])
    model.compile(optimizer="adam", loss="categorical_crossentropy", metrics=["accuracy"])
    model.fit(train, validation_data=val, epochs=10)
    loss, accuracy = model.evaluate(test)
    print(f"Test images: {test.samples}; test accuracy: {accuracy:.4f}; test loss: {loss:.4f}")
    # Save under a different name so the existing model is never overwritten.
    model.save(BASE / "ewaste_model_retrained.h5")

if __name__ == "__main__":
    main()
