#!/usr/bin/env python3
import os
import sys
from aws_cdk import App, Environment

# Add the current directory to the Python path
sys.path.insert(0, os.path.dirname(__file__))

from sarcoma_stack import SarcomaInfrastructureStack

app = App()

# Deploy to your default AWS account/region
# For production, specify account and region explicitly
SarcomaInfrastructureStack(app, "SarcomaInfrastructureStack",
    env=Environment(
        account=os.getenv('CDK_DEFAULT_ACCOUNT'),
        region=os.getenv('CDK_DEFAULT_REGION')
    )
)

app.synth()