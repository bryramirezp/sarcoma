import aws_cdk as core
import aws_cdk.assertions as assertions

from sarcoma.dev.sarcoma.dev_stack import SarcomaDevStack

# example tests. To run these tests, uncomment this file along with the example
# resource in sarcoma.dev/sarcoma.dev_stack.py
def test_sqs_queue_created():
    app = core.App()
    stack = SarcomaDevStack(app, "sarcoma-dev")
    template = assertions.Template.from_stack(stack)

#     template.has_resource_properties("AWS::SQS::Queue", {
#         "VisibilityTimeout": 300
#     })
