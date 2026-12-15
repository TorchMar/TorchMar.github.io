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

// 两次实测的回答。第二次在提示词中补了“无法确认时填 UNKNOWN_FAULT。”
const first = {
  status: 504,
  latency_ms: 15002,
  trace_id: null,
  missing_fields: ['trace_id'],
  fault_code: null,
  missing_evidence: [
    '该请求的网关错误日志及生效的超时配置',
    '上游服务处理该请求的日志或链路追踪记录'
  ]
};

const second = {
  status: 504,
  latency_ms: 15002,
  trace_id: null,
  missing_fields: ['trace_id'],
  fault_code: 'UNKNOWN_FAULT',
  missing_evidence: [
    '网关超时配置及错误日志',
    '上游服务对应请求的处理日志或调用链记录'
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

check('回答一', first);
check('回答二', second);

// 两个手工用例各自从第二份回答复制，只改一个字段。
check('手工反例', { ...second, fault_code: 'DB_DEADLOCK' });
check('耗时改成字符串', { ...second, latency_ms: '15.002s' });
