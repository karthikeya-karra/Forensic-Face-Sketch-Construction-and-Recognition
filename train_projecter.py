import torch
import torch.nn.functional as F
import torch.optim as optim
from projector import SketchProjector

# Load embeddings
sketch_embeddings = torch.load("sketch_embeddings.pt")
photo_embeddings  = torch.load("photo_embeddings.pt")

print("Sketch:", sketch_embeddings.shape)
print("Photo :", photo_embeddings.shape)

# Model
model = SketchProjector()

# Optimizer
optimizer = optim.Adam(model.parameters(), lr=0.001)

# Training
epochs = 50

for epoch in range(epochs):
    optimizer.zero_grad()

    projected = model(sketch_embeddings)

    # Cosine similarity loss (BEST for your use case)
    loss = 1 - F.cosine_similarity(projected, photo_embeddings).mean()

    loss.backward()
    optimizer.step()

    print(f"Epoch {epoch+1}/{epochs}, Loss: {loss.item():.6f}")

# Save model
torch.save(model.state_dict(), "projector.pth")

print("✅ Projector trained and saved")