# DataStorm Dashboard Deployment Guide

## Local Development

```bash
cd dashboard
npm install
npm run dev
```

Open http://localhost:3000

## Deploy to Vercel (Recommended)

### Option 1: Vercel CLI

```bash
# Install Vercel CLI
npm i -g vercel

# Login
vercel login

# Deploy
cd dashboard
vercel

# Add environment variables
vercel env add NEXT_PUBLIC_SUPABASE_URL
vercel env add NEXT_PUBLIC_SUPABASE_ANON_KEY

# Deploy to production
vercel --prod
```

### Option 2: GitHub Integration

1. Push code to GitHub
2. Go to https://vercel.com/new
3. Import your repository
4. Add environment variables:
   - `NEXT_PUBLIC_SUPABASE_URL`
   - `NEXT_PUBLIC_SUPABASE_ANON_KEY`
5. Click Deploy

## Deploy to Netlify

```bash
# Install Netlify CLI
npm i -g netlify-cli

# Login
netlify login

# Deploy
cd dashboard
netlify deploy

# Add environment variables in Netlify UI
# Then deploy to production
netlify deploy --prod
```

## Docker Deployment

```bash
# Build image
docker build -t datastorm-dashboard .

# Run container
docker run -p 3000:3000 \
  -e NEXT_PUBLIC_SUPABASE_URL=your_url \
  -e NEXT_PUBLIC_SUPABASE_ANON_KEY=your_key \
  datastorm-dashboard
```

## Environment Variables

Required for production:

- `NEXT_PUBLIC_SUPABASE_URL` - Your Supabase project URL
- `NEXT_PUBLIC_SUPABASE_ANON_KEY` - Your Supabase anonymous key

Get these from: https://app.supabase.com/project/your-project/settings/api

## Production Checklist

- [ ] Environment variables configured
- [ ] Supabase RLS policies enabled
- [ ] SSL/HTTPS enabled
- [ ] Analytics added (Google Analytics, Vercel Analytics)
- [ ] Error monitoring (Sentry)
- [ ] Performance monitoring
- [ ] CDN configured

## Custom Domain

### Vercel

```bash
vercel domains add yourdomain.com
```

### Update DNS

Add these records:

```
Type: A
Name: @
Value: 76.76.21.21

Type: CNAME
Name: www
Value: cname.vercel-dns.com
```

## Performance Tips

1. Enable Next.js Image Optimization
2. Use Incremental Static Regeneration (ISR)
3. Implement caching strategies
4. Use CDN for static assets
5. Enable Vercel Analytics

## Monitoring

```bash
# View logs
vercel logs

# Check deployment status
vercel ls
```