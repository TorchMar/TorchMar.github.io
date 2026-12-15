// 在脚本所在目录运行 npm install ajv@8.17.1，再运行 node verify-log.cjs
const Ajv = require('ajv');

const properties = {
  status: { type: 'integer' },
  latency_ms: { type: 'integer' },
  trace_id: { type: ['string', 'null'] },
  missing_fields: { type: 'array', items: { type: 'string' } },
  fault_code: { type: 'string', enum: ['UNKNOWN_FAULT', 'DB_DEADLOCK'] },
  missing_evidence: { type: 'array', items: { type: 'string' } }
};
const validate = new Ajv().compile({
  type: 'object',
  properties,
  required: Object.keys(properties),
  additionalProperties: false
});

const original = {
  status: 504,
  latency_ms: 15002,
  trace_id: null,
  missing_fields: ['trace_id'],
  fault_code: 'UNKNOWN_FAULT',
  missing_evidence: [
    '网关错误日志及超时配置',
    '该请求对应的上游服务日志或调用链记录'
  ]
};

function check(label, data) {
  if (validate(data)) {
    console.log(label, '通过');
  } else {
    const { instancePath, message } = validate.errors[0];
    console.log(label, '未通过', instancePath, message);
  }
}

// 每次都从原答复制，只改一个字段。
check('原答', original);
check('手工反例', { ...original, fault_code: 'DB_DEADLOCK' });
check('耗时改成字符串', { ...original, latency_ms: '15.002s' });
