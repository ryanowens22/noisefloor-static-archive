# DNS and Cancellation Checklist

## Before changing anything

- [ ] Confirm who currently registers `noisefloorpost.com`
- [ ] Confirm who currently hosts DNS
- [ ] Export or screenshot every DNS record
- [ ] Identify all MX records
- [ ] Identify SPF TXT records
- [ ] Identify DKIM records
- [ ] Identify DMARC records
- [ ] Identify email verification records
- [ ] Identify any Google Workspace or Microsoft 365 records
- [ ] Confirm the domain will remain registered after Squarespace hosting is canceled

## GitHub Pages test

- [ ] GitHub Actions deployment succeeds
- [ ] Temporary GitHub Pages URL loads
- [ ] Homepage matches the current site
- [ ] Mobile layout works
- [ ] Images load
- [ ] Fonts load
- [ ] Contact links work
- [ ] No broken internal links
- [ ] No important console errors
- [ ] HTTPS works on the temporary Pages URL

## Domain cutover

- [ ] Add the custom domain in GitHub Pages settings
- [ ] Change only the website-related DNS records
- [ ] Preserve all email-related DNS records
- [ ] Verify `www.noisefloorpost.com`
- [ ] Verify `noisefloorpost.com`
- [ ] Verify HTTPS certificate
- [ ] Test email sending and receiving
- [ ] Test from a cellular connection and a second browser

## Before canceling Squarespace

- [ ] Wait for DNS propagation and verify the site repeatedly
- [ ] Download any invoices, analytics, form submissions, or account records needed
- [ ] Keep a local backup of the original site and assets
- [ ] Confirm the GitHub repository is accessible
- [ ] Confirm at least one additional owner has repository access if desired
- [ ] Cancel website hosting only after every item above passes
