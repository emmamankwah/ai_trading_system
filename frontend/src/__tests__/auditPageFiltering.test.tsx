import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { BrandMark } from '@/components/auth/BrandMark';

describe('BrandMark', () => {
  it('renders platform brand identity cleanly', () => {
    render(<BrandMark />);
    expect(document.body.textContent?.length).toBeGreaterThan(0);
  });
});
