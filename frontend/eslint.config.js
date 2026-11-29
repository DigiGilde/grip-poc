import eslintReact from '@eslint-react/eslint-plugin';
import js from '@eslint/js';
import tanstackQuery from '@tanstack/eslint-plugin-query';
import vitest from '@vitest/eslint-plugin';
import { createTypeScriptImportResolver } from 'eslint-import-resolver-typescript';
import importX from 'eslint-plugin-import-x';
import jestDom from 'eslint-plugin-jest-dom';
import jsxA11y from 'eslint-plugin-jsx-a11y-x';
import reactHooks from 'eslint-plugin-react-hooks';
import reactRefresh from 'eslint-plugin-react-refresh';
import testingLibrary from 'eslint-plugin-testing-library';
import globals from 'globals';
import tseslint from 'typescript-eslint';

export default tseslint.config(
  { ignores: ['dist', 'src/components/nldd/nldd-elements.d.ts'] },
  {
    files: ['**/*.{js,mjs}'],
    extends: [js.configs.recommended],
    languageOptions: {
      ecmaVersion: 2022,
      // The check scripts pass functions to page.evaluate, which run in the browser.
      globals: { ...globals.node, ...globals.browser },
    },
  },
  {
    files: ['public/sw.js'],
    languageOptions: { globals: globals.serviceworker },
  },
  {
    extends: [
      js.configs.recommended,
      ...tseslint.configs.strictTypeChecked,
      ...tseslint.configs.stylisticTypeChecked,
      eslintReact.configs['recommended-type-checked'],
      eslintReact.configs['disable-conflict-eslint-plugin-react-hooks'],
      jsxA11y.configs.recommended,
      ...tanstackQuery.configs['flat/recommended'],
      importX.flatConfigs.recommended,
      importX.flatConfigs.typescript,
    ],
    files: ['**/*.{ts,tsx}'],
    languageOptions: {
      ecmaVersion: 2022,
      globals: globals.browser,
      parserOptions: {
        projectService: true,
        tsconfigRootDir: import.meta.dirname,
      },
    },
    settings: {
      'import-x/resolver-next': [createTypeScriptImportResolver()],
    },
    plugins: {
      'react-hooks': reactHooks,
      'react-refresh': reactRefresh,
    },
    rules: {
      ...reactHooks.configs.recommended.rules,
      'react-refresh/only-export-components': [
        'error',
        {
          allowConstantExport: true,
          // Dev-only switches that export their hook next to the component.
          allowExportNames: [
            'useViewingAs',
            'useCanSwitchDevPerson',
            'useExampleVisit',
            'useCanSwitchExamplePerson',
          ],
        },
      ],
      '@typescript-eslint/no-unused-vars': [
        'error',
        { argsIgnorePattern: '^_', varsIgnorePattern: '^_' },
      ],
      // `onClick={() => setOpen(true)}` and `return setProblem('...')` as an
      // early exit from an async handler are the house style.
      '@typescript-eslint/no-confusing-void-expression': 'off',
      // Counts and amounts in Dutch UI strings are numbers by nature.
      '@typescript-eslint/restrict-template-expressions': ['error', { allowNumber: true }],
      // `'overrun' | 'free_room' | string` documents the known API values while staying open.
      '@typescript-eslint/no-redundant-type-constituents': 'off',
      // Contradicts no-non-null-assertion: it rewrites `x as T` into `x!`.
      '@typescript-eslint/non-nullable-type-assertion-style': 'off',
      // `() => {}` is the deliberate no-op default for optional callbacks.
      '@typescript-eslint/no-empty-function': ['error', { allow: ['arrowFunctions'] }],
      // `name || 'fallback'` deliberately treats an empty string, 0 or false as absent.
      // `(a || b) && c` is a truthiness test, not a fallback.
      '@typescript-eslint/prefer-nullish-coalescing': [
        'error',
        { ignorePrimitives: true, ignoreMixedLogicalExpressions: true },
      ],
      // The types describe API responses and nldd event details; the checks
      // against data that does not match them are deliberate defence.
      '@typescript-eslint/no-unnecessary-condition': 'off',
      '@typescript-eslint/no-unnecessary-type-conversion': 'off',
      // With noUncheckedIndexedAccess, `!` marks an index the code has just checked.
      '@typescript-eslint/no-non-null-assertion': 'off',
      // String(x) deliberately coerces untyped nldd event values and fetch
      // inputs; objects in template literals stay caught by restrict-template-expressions.
      '@typescript-eslint/no-base-to-string': 'off',
      // TypeScript already checks imports; these rules re-resolve every module.
      'import-x/namespace': 'off',
      'import-x/default': 'off',
      'import-x/named': 'off',
      'import-x/no-named-as-default-member': 'off',
      'import-x/no-duplicates': 'error',
      'import-x/no-cycle': 'error',
      'import-x/no-self-import': 'error',
      'import-x/no-useless-path-segments': 'error',
      'import-x/no-extraneous-dependencies': 'error',
      'import-x/no-mutable-exports': 'error',
      'import-x/first': 'error',
      // Rows from server data without an id of their own, and runs of rich
      // text that never reorder, are keyed by position on purpose.
      '@eslint-react/no-array-index-key': 'off',
      // Refs are named for what they hold (`heading`, `saved`), not with a Ref suffix.
      '@eslint-react/naming-convention-ref-name': 'off',
      // A boolean expression passed straight to a boolean attribute of an
      // nldd-* custom element. React renders `false` as the literal attribute
      // `current="false"`, and a custom element reads mere presence as true,
      // so `current={false}` turns the thing ON. Write `current={orUndef(x)}`
      // (from components/nldd/events) instead.
      'no-restricted-syntax': [
        'error',
        {
          selector:
            'JSXElement[openingElement.name.name=/^nldd-/] > JSXOpeningElement >' +
            ' JSXAttribute[name.name=/^(checked|selected|expanded|expandable|invalid|valid|disabled|required|loading|current|navigation|button|sticky-header|sticky-footer|has-content|hide-back)$/]' +
            ' > JSXExpressionContainer >' +
            ' :matches(Identifier, MemberExpression, UnaryExpression, BinaryExpression, LogicalExpression)',
          message:
            'Boolean attributes on nldd-* elements must be `true | undefined`, never `false`. ' +
            'Wrap it: current={orUndef(x)}, see src/components/nldd/events.ts.',
        },
      ],
    },
  },
  {
    files: ['src/**/*.test.{ts,tsx}', 'src/**/testing.{ts,tsx}', 'src/test/**/*.{ts,tsx}'],
    extends: [
      vitest.configs.recommended,
      testingLibrary.configs['flat/react'],
      jestDom.configs['flat/recommended'],
    ],
    rules: {
      // nldd-* elements stay unregistered in tests and have no roles, so tests
      // query the light DOM directly (see src/test/setup.ts).
      'testing-library/no-node-access': 'off',
      'testing-library/no-container': 'off',
      // A render result is named for the scenario it renders.
      'testing-library/render-result-naming-convention': 'off',
      // toHaveTextContent matches a substring; the tests assert the exact text.
      'jest-dom/prefer-to-have-text-content': 'off',
      // The value of an unregistered nldd-* field is an attribute, not a property.
      'jest-dom/prefer-to-have-value': 'off',
      // setup.ts cleans up explicitly, and a test may unmount to render again.
      'testing-library/no-manual-cleanup': 'off',
      // Fetch mocks are async so they return a Promise, like fetch.
      '@typescript-eslint/require-await': 'off',
      '@typescript-eslint/no-empty-function': 'off',
      // The guard tests assert through a helper.
      'vitest/expect-expect': [
        'error',
        { assertFunctionNames: ['expect', 'expectOnly', 'expectWithin'] },
      ],
    },
  },
);
