import js from '@eslint/js';
import tseslint from 'typescript-eslint';
import reactHooks from 'eslint-plugin-react-hooks';

export default tseslint.config(
  { ignores: ['dist', 'node_modules'] },
  {
    extends: [js.configs.recommended, ...tseslint.configs.recommended],
    files: ['**/*.{ts,tsx}'],
    plugins: {
      'react-hooks': reactHooks,
    },
    rules: {
      ...reactHooks.configs.recommended.rules,
      'no-eval': 'error',
      'no-implied-eval': 'error',
      'no-new-func': 'error',
      'no-restricted-properties': [
        'error',
        { property: 'innerHTML', message: 'Direct innerHTML assignment is banned (frontend_spec §9 S-9).' },
        { property: 'outerHTML', message: 'Direct outerHTML assignment is banned (frontend_spec §9 S-9).' },
      ],
      'no-restricted-syntax': [
        'error',
        {
          selector: 'JSXAttribute[name.name="dangerouslySetInnerHTML"]',
          message: 'dangerouslySetInnerHTML is banned (frontend_spec §9 S-9).',
        },
        {
          selector: 'CallExpression[callee.name="parseFloat"]',
          message: 'parseFloat is banned outside lib/decimal.ts (frontend_spec §5.6).',
        },
      ],
    },
  },
  {
    files: ['src/lib/decimal.ts'],
    rules: {
      'no-restricted-syntax': 'off',
    },
  },
);
