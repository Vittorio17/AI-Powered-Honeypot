import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import joblib
import subprocess
import warnings
import os

warnings.filterwarnings('ignore')

# --- CONFIGURAZIONE ---
CSV_PATH = '../collected_data/dataset_attacks.csv'
# ATTENZIONE: Inserisci qui il percorso esatto e il nome del modello usato dalla tua API FastAPI!
MODEL_PATH = 'bash_classifier_v2.joblib' 

def main():
    print(" Avvio procedura di Continuous Training...\n")
    
    # 1. Verifica esistenza file
    if not os.path.exists(CSV_PATH):
        print(f" Errore: File {CSV_PATH} non trovato. Nessun dato per il training.")
        return

    # 2. Caricamento e pulizia dati
    print(f" Caricamento storico dati da '{CSV_PATH}'...")
    df = pd.read_csv(CSV_PATH, header=None, on_bad_lines='skip')
    df.columns = ['Timestamp', 'IP', 'Command', 'Target', 'Confidence']
    df = df.dropna(subset=['Command', 'Target'])
    
    tot_righe = len(df)
    print(f" Trovati {tot_righe} comandi validi per l'addestramento.")

    X = df['Command']
    y = df['Target']

    # 3. Addestramento
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.15, random_state=42)

    pipeline = Pipeline([
        ('tfidf', TfidfVectorizer(ngram_range=(1, 3), max_features=5000)),
        ('clf', RandomForestClassifier(n_estimators=100, random_state=42, class_weight='balanced', n_jobs=-1))
    ])

    pipeline.fit(X_train, y_train)

    # 4. Valutazione e Metriche
    print("\n Resoconto Precisione Modello Aggiornato:")
    y_pred = pipeline.predict(X_test)
    print(classification_report(y_test, y_pred))

    # 5. Salvataggio e Sovrascrittura
    model_data = {
        'model': pipeline.named_steps['clf'],      # Il classificatore (RandomForest)
        'vectorizer': pipeline.named_steps['tfidf'] # Il vettorizzatore (Tfidf)
    }
    joblib.dump(model_data, MODEL_PATH)
    print(f" Nuovo modello iniettato con successo in: '{MODEL_PATH}'")

    # 6. Riavvio dell'infrastruttura (Hot Reload)
    print(" Riavvio del container API per caricare il nuovo cervello in RAM...")
    try:
        # Questo comando dice a Docker di riavviare solo l'API e il Worker
        subprocess.run(["docker-compose", "restart", "ai_classifier_api", "ai_pipeline_worker"], check=True)
        print(" Infrastruttura riavviata! Il nuovo modello è ora IN PRODUZIONE.")
    except Exception as e:
        print(f" Modello salvato, ma non sono riuscito a riavviare Docker in automatico: {e}")
        print("-> Lancia manualmente: docker-compose restart ai_classifier_api")

if __name__ == "__main__":
    main()