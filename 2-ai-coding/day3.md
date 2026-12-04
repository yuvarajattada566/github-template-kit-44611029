# Sample Invoice Extraction

## Sample input

```text
Hi Ananya,

Thank you for your business. Please find attached Invoice #INV-2026-084 for Website UI/UX Redesign, covering the work completed on November 1 – November 30, 2026.

- **Amount Due:** ₹45,000
- **Due Date:** December 18, 2026
- **Payment Methods:** NEFT/IMPS Bank Transfer, UPI (pixelcraft@okaxis), or Payment Link (https://example.com)

Thank you for choosing PixelCraft Studios!

Hi Ananya,

Thank you for your business. Please find attached Invoice #INV-2026-085 for Website Development Services, covering the work completed on November 1 – November 30, 2026.

- **Amount Due:** ₹55,000
- **Due Date:** December 20, 2026
- **Payment Methods:** NEFT/IMPS Bank Transfer, UPI (pixelcraft@okaxis), or Payment Link (https://example.com)

Thank you for choosing PixelCraft Studios!

Hi Ananya,

Thank you for your business. Please find attached Invoice #INV-2026-086 for Mobile App UI Design, covering the work completed on November 1 – November 30, 2026.

- **Amount Due:** ₹32,000
- **Due Date:** December 22, 2026
- **Payment Methods:** NEFT/IMPS Bank Transfer, UPI (pixelcraft@okaxis), or Payment Link (https://example.com)

Thank you for choosing PixelCraft Studios!

Hi Ananya,

Thank you for your business. Please find attached Invoice #INV-2026-087 for Branding and Graphic Design Services, covering the work completed on November 1 – November 30, 2026.

- **Amount Due:** ₹28,000
- **Due Date:** December 24, 2026
- **Payment Methods:** NEFT/IMPS Bank Transfer, UPI (pixelcraft@okaxis), or Payment Link (https://example.com)

Thank you for choosing PixelCraft Studios!

Hi Ananya,

Thank you for your business. Please find attached Invoice #INV-2026-088 for Website Maintenance and Optimization, covering the work completed on November 1 – November 30, 2026.

- **Amount Due:** ₹18,000
- **Due Date:** December 26, 2026
- **Payment Methods:** NEFT/IMPS Bank Transfer, UPI (pixelcraft@okaxis), or Payment Link (https://example.com)

Thank you for choosing PixelCraft Studios!
```

## Output

```json
[
  {
    "name": "Ananya",
    "date": "December 18, 2026",
    "amount": 45000,
    "category": "Website UI/UX Redesign"
  },
  {
    "name": "Ananya",
    "date": "December 20, 2026",
    "amount": 55000,
    "category": "Website Development Services"
  },
  {
    "name": "Ananya",
    "date": "December 22, 2026",
    "amount": 32000,
    "category": "Mobile App UI Design"
  },
  {
    "name": "Ananya",
    "date": "December 24, 2026",
    "amount": 28000,
    "category": "Branding and Graphic Design Services"
  },
  {
    "name": "Ananya",
    "date": "December 26, 2026",
    "amount": 18000,
    "category": "Website Maintenance and Optimization"
  }
]
```
