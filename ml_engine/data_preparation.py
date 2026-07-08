"""
Data Preparation Module.
Handles loading, Regex normalization, and Synthetic Data Augmentation.
"""
import pandas as pd
import re
import random
import logging
from typing import List
import config

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class DataBuilder:
    
    @staticmethod
    def normalize_command(text: str) -> str:
        """Applies Regex normalization to a single bash command."""
        if not isinstance(text, str):
            return ""
        
        text = re.sub(config.REGEX_PATTERNS['url'], '<URL>', text)
        text = re.sub(config.REGEX_PATTERNS['ip'], '<IP>', text)
        text = re.sub(config.REGEX_PATTERNS['email'], '<EMAIL>', text)
        text = re.sub(config.REGEX_PATTERNS['spaces'], ' ', text).strip()
        
        return text

    @staticmethod
    def _generate_evasion(num_variants: int) -> List[str]:
        """Private method to generate Evasion variants."""
        variants = []
        paths = ['/tmp/.d', '/dev/shm/.f', '/var/run/k', '~/.ssh/test']
        log_files = ['/var/log/auth.log', '~/.bash_history', '/var/log/messages']
        
        for _ in range(num_variants):
            p = random.choice(paths)
            variants.append(f"rm -rf {p}; >{p}; (cp $SHELL {p} || chmod 777 {p}); >{p}||rm -rf {p}")
            variants.append(f"cat /dev/null > {random.choice(log_files)}")
            variants.append(f"history -c && unset HISTFILE && pkill -9 -f {random.choice(['wget', 'curl'])}")
            
        return variants

    @staticmethod
    def _generate_noise(num_variants: int) -> List[str]:
        """Private method to generate Noise variants."""
        variants = []
        paths = ['/tmp', '/var', '/etc', '~', '/']
        
        for _ in range(num_variants):
            variants.append(f"{random.choice(['ls', 'cd', 'pwd'])} {random.choice(paths)}")
            variants.append(f"{random.choice(['ls', 'll'])} {random.choice(['-la', '-l'])} {random.choice(paths)}")
            variants.append(f"echo {random.choice(['test', 'ok'])} | wc -c")
            
        return variants

    @classmethod
    def build_dataset(cls):
        """Main pipeline: Load -> Augment -> Deduplicate -> Save."""
        logging.info(f"Loading raw data from {config.RAW_DATA_PATH}...")
        try:
            df = pd.read_csv(config.RAW_DATA_PATH, header=None, names=['normalized_command', 'Target', 'bash_command'])
        except FileNotFoundError:
            logging.error("Raw data file not found. Check config.py paths.")
            return

        logging.info("Generating synthetic data for minority classes...")
        new_evasion = cls._generate_evasion(config.NUM_EVASION_VARIANTS)
        new_noise = cls._generate_noise(config.NUM_NOISE_VARIANTS)

        df_evasion = pd.DataFrame({'normalized_command': new_evasion, 'Target': 'Evasion', 'bash_command': new_evasion})
        df_noise = pd.DataFrame({'normalized_command': new_noise, 'Target': 'Noise', 'bash_command': new_noise})

        logging.info("Merging and removing duplicates...")
        df_final = pd.concat([df, df_evasion, df_noise], ignore_index=True)
        df_final = df_final.drop_duplicates(subset=['normalized_command'])

        logging.info(f"\nFinal Class Distribution:\n{df_final['Target'].value_counts()}")
        
        df_final.to_csv(config.PROCESSED_DATA_PATH, index=False, header=False)
        logging.info(f"Processed dataset saved to {config.PROCESSED_DATA_PATH}")

if __name__ == "__main__":
    DataBuilder.build_dataset()