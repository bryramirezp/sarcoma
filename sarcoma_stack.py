from aws_cdk import (
    Stack,
    Duration,
    RemovalPolicy,
    aws_s3 as s3,
    aws_dynamodb as dynamodb,
    aws_lambda as _lambda,
    aws_events as events,
    aws_events_targets as targets,
    aws_stepfunctions as sfn,
    aws_stepfunctions_tasks as tasks,
    aws_apigateway as apigateway,
)
from constructs import Construct
import os
from dotenv import load_dotenv

class SarcomaInfrastructureStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # Load environment variables from .env file
        load_dotenv()

        # ==============================================================================
        # 1. ALMACENAMIENTO (Data Lake & Metadata)
        # ==============================================================================
        
        # S3: Aquí caerán los PDFs crudos y los JSONs procesados
        raw_bucket = s3.Bucket(self, "SarcomaRawLake",
            bucket_name="sarcoma-dev-datalake-v1", # Nombre único global
            versioned=False,
            removal_policy=RemovalPolicy.DESTROY, # OJO: Solo para dev. En prod: RETAIN
            auto_delete_objects=True,
            lifecycle_rules=[
                s3.LifecycleRule(expiration=Duration.days(365)) # Limpieza automática
            ]
        )

        # DynamoDB: Catálogo de papers y estado del procesamiento
        metadata_table = dynamodb.Table(self, "SarcomaMetadata",
            table_name="SarcomaPapersCatalog",
            partition_key=dynamodb.Attribute(name="paper_id", type=dynamodb.AttributeType.STRING),
            sort_key=dynamodb.Attribute(name="publish_date", type=dynamodb.AttributeType.STRING),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST, # Esencial para Free Tier
            removal_policy=RemovalPolicy.DESTROY
        )

        # ==============================================================================
        # 2. CÓMPUTO (El Cerebro - Lambda)
        # ==============================================================================
        
        # Esta función contiene tu lógica de BioPython + Request al LLM
        scraper_lambda = _lambda.Function(self, "BioScraperFunction",
            runtime=_lambda.Runtime.PYTHON_3_10,
            handler="main.handler", # Archivo main.py, función handler
            code=_lambda.Code.from_asset("lambda_src"), # Carpeta local con tu código
            timeout=Duration.minutes(5), # Damos tiempo para descargar y leer PDFs
            memory_size=512, # Un poco más de RAM para procesar texto
        )

        # Permisos: La Lambda necesita llaves para entrar a la casa
        raw_bucket.grant_read_write(scraper_lambda)
        metadata_table.grant_read_write_data(scraper_lambda)

        # ==============================================================================
        # 3. ORQUESTACIÓN (El Jefe - Step Functions)
        # ==============================================================================
        
        # Definimos la tarea: Ejecutar la Lambda
        scrape_task = tasks.LambdaInvoke(self, "Ejecutar_Scraper_BioPython",
            lambda_function=scraper_lambda,
            output_path="$.Payload" # Pasamos el resultado al siguiente paso (si hubiera)
        )

        # Definimos el flujo (Por ahora lineal, luego podrás agregar ramificaciones)
        definition = scrape_task 
        # En el futuro: scrape_task.next(vectorize_task).next(notify_task)

        state_machine = sfn.StateMachine(self, "SarcomaOrchestrator",
            definition=definition,
            timeout=Duration.minutes(10),
            state_machine_name="Sarcoma-Daily-Research-Pipeline"
        )

        # ==============================================================================
        # 4. GATILLO (El Reloj - EventBridge)
        # ==============================================================================
        
        # Regla: Ejecutar cada 24 horas
        daily_rule = events.Rule(self, "DailyResearchTrigger",
            schedule=events.Schedule.rate(Duration.hours(24)),
            description="Dispara el pipeline de investigación de Sarcoma diariamente"
        )

        # Conectar el reloj con la máquina de estados
        daily_rule.add_target(targets.SfnStateMachine(state_machine))

        # ==============================================================================
        # 5. API GATEWAY (Acceso HTTP Público)
        # ==============================================================================
        
        # API para disparar el proceso manualmente desde web/postman
        api = apigateway.LambdaRestApi(self, "SarcomaApi",
            handler=scraper_lambda,
            description="API pública para el Sarcoma Research Pipeline",
            proxy=False, # Desactivamos proxy por defecto para definir rutas limpias
            default_cors_preflight_options=apigateway.CorsOptions(
                allow_origins=apigateway.Cors.ALL_ORIGINS, # ⚠️ En prod, restringe esto a tu dominio
                allow_methods=apigateway.Cors.ALL_METHODS,
                allow_headers=["Content-Type", "Authorization"]
            )
        )

        # Ruta: POST /trigger
        trigger_resource = api.root.add_resource("trigger")
        trigger_resource.add_method("POST") # Integra automáticamente con scraper_lambda