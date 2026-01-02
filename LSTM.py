import os
import requests
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, Dataset
from sklearn.model_selection import train_test_split
import numpy as np
from collections import Counter
import string
import random

# URL for the Project Gutenberg text (example: "Pride and Prejudice" by Jane Austen)
gutenberg_url = 'https://www.gutenberg.org/files/1342/1342-0.txt'
local_file = 'gutenberg_corpus.txt'

# Function to download and save the text
def download_gutenberg_text(url, file_path):
    if not os.path.exists(file_path):
        print(f"Downloading text from {url}...")
        response = requests.get(url)
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(response.text)
        print(f"Text saved locally as {file_path}")
    else:
        print(f"Using cached text from {file_path}")

# Function to load the saved text
def load_gutenberg_text(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        return f.read()

# Function to preprocess the text into sequences
def preprocess_text(text, sequence_length):
    # Remove Gutenberg header/footer, punctuation, and lowercase the text
    start_idx = text.find("*** START OF THIS PROJECT GUTENBERG EBOOK")
    end_idx = text.find("*** END OF THIS PROJECT GUTENBERG EBOOK")
    if start_idx != -1 and end_idx != -1:
        text = text[start_idx:end_idx]

    translator = str.maketrans('', '', string.punctuation)
    cleaned_text = text.translate(translator).lower().split()

    # Build a larger vocabulary
    word_counts = Counter(cleaned_text)
    vocab = {word: i+1 for i, word in enumerate(word_counts.keys())}  # Include all words in the vocabulary
    vocab_size = len(vocab) + 1  # For padding index

    # Convert text to sequences of word indices
    sequences = []
    labels = []
    for i in range(len(cleaned_text) - sequence_length):
        sequence = cleaned_text[i:i+sequence_length]
        label = cleaned_text[i+sequence_length]
        sequences.append([vocab[word] for word in sequence])
        labels.append(vocab[label])
    
    return sequences, labels, vocab, vocab_size

# Define the LSTM model
class LSTMModel(nn.Module):
    def __init__(self, vocab_size, embedding_dim, hidden_size, output_size, num_layers=1):
        super(LSTMModel, self).__init__()
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        # Embedding layer
        self.embedding = nn.Embedding(vocab_size, embedding_dim)
        # LSTM layer
        self.lstm = nn.LSTM(embedding_dim, hidden_size, num_layers, batch_first=True)
        # Fully connected layer
        self.fc = nn.Linear(hidden_size, output_size)

    def forward(self, x):
        x = self.embedding(x)
        h0 = torch.zeros(self.num_layers, x.size(0), self.hidden_size).to(x.device)
        c0 = torch.zeros(self.num_layers, x.size(0), self.hidden_size).to(x.device)
        out, _ = self.lstm(x, (h0, c0))
        out = self.fc(out[:, -1, :])  # Output the final time step
        return out

# Custom Dataset for text
class TextDataset(Dataset):
    def __init__(self, sequences, labels):
        self.sequences = sequences
        self.labels = labels

    def __len__(self):
        return len(self.sequences)

    def __getitem__(self, index):
        return torch.tensor(self.sequences[index]), torch.tensor(self.labels[index])

# Function to generate predicted strings
def generate_text(model, vocab, inv_vocab, start_sequence, num_words=5, temperature=1.0):
    model.eval()
    words = start_sequence.split()
    current_sequence = [vocab.get(word, 0) for word in words]

    for _ in range(num_words):
        input_seq = [0] * (sequence_length - len(current_sequence)) + current_sequence[-sequence_length+1:]
        input_tensor = torch.tensor(input_seq).unsqueeze(0).to(device)
        with torch.no_grad():
            output = model(input_tensor).squeeze()

        # Ensure output_probs is 1D or 2D
        output_probs = torch.nn.functional.softmax(output / temperature, dim=-1)
        predicted_index = torch.multinomial(output_probs, 1).item()

        current_sequence.append(predicted_index)
        words.append(inv_vocab.get(predicted_index, "<UNK>"))
    
    return ' '.join(words)

# Training the LSTM model
def train_model(model, criterion, optimizer, train_loader, num_epochs=10):
    for epoch in range(num_epochs):
        total_loss = 0
        for inputs, labels in train_loader:
            inputs, labels = inputs.to(device), labels.to(device)
            outputs = model(inputs)
            loss = criterion(outputs, labels)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            total_loss += loss.item()
        print(f'Epoch [{epoch+1}/{num_epochs}], Loss: {total_loss/len(train_loader):.4f}')

# Download and load the text
download_gutenberg_text(gutenberg_url, local_file)
text = load_gutenberg_text(local_file)

# Hyperparameters
embedding_dim = 100  # Adjusted for larger vocabulary
hidden_size = 128
num_layers = 2
num_epochs = 30  # More training time for larger vocab
learning_rate = 0.001
batch_size = 64
sequence_length = 20  # Adjusted for text

# Preprocess the text with a larger vocabulary
sequences, labels, vocab, vocab_size = preprocess_text(text, sequence_length)
inv_vocab = {v: k for k, v in vocab.items()}

# Split data into training and testing sets
X_train, X_test, Y_train, Y_test = train_test_split(sequences, labels, test_size=0.2, random_state=42)

# Prepare PyTorch dataloaders
train_dataset = TextDataset(X_train, Y_train)
test_dataset = TextDataset(X_test, Y_test)
train_loader = DataLoader(dataset=train_dataset, batch_size=batch_size, shuffle=True)
test_loader = DataLoader(dataset=test_dataset, batch_size=batch_size, shuffle=False)

# Initialize the model, loss function, and optimizer
device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
model = LSTMModel(vocab_size, embedding_dim, hidden_size, vocab_size, num_layers).to(device)

# Use CrossEntropyLoss for classification tasks
criterion = nn.CrossEntropyLoss()

# Optimizer
optimizer = optim.Adam(model.parameters(), lr=learning_rate)

# Train the model
train_model(model, criterion, optimizer, train_loader, num_epochs)

# Ask the user what they'd like the program to write about
user_input = input("What would you like the program to write about? ")

# If the word exists in the vocabulary, use it; otherwise, pick a random word
if user_input in vocab:
    start_word = user_input
else:
    print(f"The word '{user_input}' was not found in the vocabulary. Using a random word instead.")
    start_word = random.choice(list(vocab.keys()))

# Generate and print five predicted strings starting with the user-provided or random word
for i in range(5):
    predicted_text = generate_text(model, vocab, inv_vocab, start_word, num_words=5)
    print(f"Predicted Text {i+1}: {predicted_text}")
