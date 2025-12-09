import json
import os
import boto3
import urllib.request

# Ensure writable HOME for libraries that may try to write user files (Lambda root is read-only)
os.environ.setdefault("HOME", "/tmp")

# Import Biopython after forcing HOME to /tmp so Entrez doesn't try to write to a read-only home
from Bio import Entrez
from pinecone import Pinecone

# Configuración desde el CDK
LLM_API_URL = os.environ.get('LLM_API_URL')
LLM_API_KEY = os.environ.get('LLM_API_KEY')
LLM_MODEL = os.environ.get('LLM_MODEL')

# Configuración de BioPython (NCBI Entrez)
Entrez.email = os.environ.get('PUBMED_EMAIL')
Entrez.capi_key = os.environ.get('PUBMED_API_KEY')

def search_sarcoma_papers(query="Alveolar Soft Part Sarcoma", max_results=10):
    """
    Busca papers en PubMed y retorna una lista de IDs.
    """
    try:
        # Agregar filtro de fecha: papers publicados desde 1900
        full_query = f'{query} AND ("1900"[Date - Publication] : "3000"[Date - Publication])'
        # Debug: log Entrez config and query
        print("DEBUG Entrez.email:", Entrez.email)
        print("DEBUG Entrez.api_key:", bool(Entrez.api_key))
        print(f"🔎 Buscando en PubMed: {full_query}...")
        handle = Entrez.esearch(db="pubmed", term=full_query, retmax=max_results, sort="relevance")
        record = Entrez.read(handle)
        handle.close()
        return record["IdList"]
    except Exception as e:
        import traceback
        print(f"❌ Error buscando en PubMed: {e}")
        traceback.print_exc()
        return []

def fetch_paper_details(paper_id):
    """
    Obtiene el título y abstract de un paper dado su ID.
    """
    try:
        print(f"📄 Descargando detalles del paper {paper_id}...")
        handle = Entrez.efetch(db="pubmed", id=paper_id, retmode="xml")
        records = Entrez.read(handle)
        handle.close()
        
        if not records or 'PubmedArticle' not in records:
            return None
            
        article = records['PubmedArticle'][0]['MedlineCitation']['Article']
        title = article.get('ArticleTitle', 'No Title')
        abstract_list = article.get('Abstract', {}).get('AbstractText', [])
        
        # Unir partes del abstract si es una lista
        abstract_text = " ".join(abstract_list) if isinstance(abstract_list, list) else str(abstract_list)
        
        return f"Title: {title}\n\nAbstract: {abstract_text}"
    except Exception as e:
        print(f"❌ Error descargando paper {paper_id}: {e}")
        return None

def call_llm_analysis(text_content):
    """
    Función auxiliar para llamar a tu API de LLM
    """
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {LLM_API_KEY}"
    }
    
    prompt = f"""
    ### ROLE
    Act as a senior oncologist researcher specialized in Alveolar Soft Part Sarcoma (ASPS).

    ### TASK
    Analyze the following text extracted from a medical paper to identify relevant therapeutic and prognostic findings.

    ### OUTPUT FORMAT
    Return ONLY a valid JSON object (without markdown code blocks ```json ... ```) with the following exact structure:
    {{
        "drugs_mentioned": ["list", "of", "identified", "drugs"],
        "survival_rate": "string with survival data (e.g., '5-year OS 60%') or null if not present",
        "study_outcome": "technical and concise summary of the study's conclusion (maximum 50 words)"
    }}
    
    ### TEXT
    {text_content[:2000]} 
    """
    
    payload = {
        "model": LLM_MODEL,
        "messages": [{"role": "user", "content": prompt}]
    }
    
    # Llamada HTTP nativa (para evitar dependencias externas en este paso)
    req = urllib.request.Request(LLM_API_URL, data=json.dumps(payload).encode('utf-8'), headers=headers)
    try:
        with urllib.request.urlopen(req) as response:
            result = json.loads(response.read().decode('utf-8'))
            return result
    except Exception as e:
        print(f"Error llamando al LLM: {e}")
        return None

def handler(event, context):
    print("🧬 Iniciando Sarcoma.dev Pipeline...")
    
    # Initialize Pinecone client (conditional)
    pinecone_api_key = os.environ.get('PINECONE_API_KEY', '').strip()
    pinecone_index_name = os.environ.get('PINECONE_INDEX', '').strip()
    pc = None
    index = None
    if pinecone_api_key and pinecone_index_name:
        try:
            pc = Pinecone(api_key=pinecone_api_key)
            index = pc.Index(pinecone_index_name)
            print(f"✅ Connected to Pinecone index: {pinecone_index_name}")
        except Exception as e:
            print(f"❌ Pinecone connection failed: {e}")
            pc = None
            index = None
    else:
        print("⚠️ Pinecone disabled (missing PINECONE_API_KEY or PINECONE_INDEX).")
    
    # 1. Búsqueda en PubMed (BioPython)
    paper_ids = search_sarcoma_papers(query="Alveolar Soft Part Sarcoma", max_results=10)
    
    if not paper_ids:
        print("⚠️ No se encontraron papers.")
        return {
            'statusCode': 200,
            'body': json.dumps('No papers found')
        }
    
    processed_count = 0
    for paper_id in paper_ids:
        paper_text = fetch_paper_details(paper_id)
        
        if not paper_text:
            print(f"⚠️ No se pudo descargar el contenido del paper {paper_id}")
            continue

        print(f"✅ Paper encontrado: {paper_id}")
        
        # 2. Llamada al Agente IA (GLM-4.6)
        ai_analysis = call_llm_analysis(paper_text)
        
        print("🤖 Análisis de IA completado:", ai_analysis)
        
        # 3. (Opcional) Almacenar en Pinecone si está disponible
        if index and ai_analysis:
            try:
                # Crear un vector simple (en producción, usa embeddings reales)
                vector = [0.1] * 1536  # Placeholder para 1536 dimensiones
                index.upsert(vectors=[(paper_id, vector, {"analysis": json.dumps(ai_analysis)})])
                print(f"📥 Almacenado en Pinecone: {paper_id}")
            except Exception as e:
                print(f"❌ Error almacenando en Pinecone: {e}")
        
        processed_count += 1
    
    return {
        'statusCode': 200,
        'body': json.dumps(f'Pipeline ejecutado con éxito. Papers procesados: {processed_count}')
    }