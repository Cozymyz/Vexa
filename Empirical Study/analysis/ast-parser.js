const fs = require('fs');
const parser = require('@babel/parser');

const filePath = process.argv[2];
if (!filePath) {
    console.error('Usage: node ast-parser.js <file-path>');
    process.exit(1);
}

try {
    const code = fs.readFileSync(filePath, 'utf8');
    const ast = parser.parse(code, {
        sourceType: 'module',
        plugins: ['typescript', 'decorators-legacy'] // 支持TS和装饰器
    });
    // 输出AST的JSON
    console.log(JSON.stringify(ast));
} catch (err) {
    // 解析失败时输出错误信息，但不要中断流程
    console.error(`Parse error: ${err.message}`);
    process.exit(1);
}