FROM public.ecr.aws/lambda/python:3.12

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt --target "${LAMBDA_TASK_ROOT}"
COPY src/csv_report "${LAMBDA_TASK_ROOT}/csv_report"

CMD ["csv_report.lambda_handler.handler"]
