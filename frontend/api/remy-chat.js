// Keep browser headers out of the tunnel and preserve the multipart boundary.
export async function PATCH(request) {
  return forward(request, 'users/me/character')
}

export async function POST(request) {
  const voice = request.headers.get('content-type')?.startsWith('multipart/form-data')
  return forward(request, voice ? 'chat/voice' : 'chat')
}

async function forward(request, path) {
  const authorization = request.headers.get('authorization')
  if (!authorization) return Response.json({ detail: 'Unauthorized' }, { status: 401 })

  const contentType = request.headers.get('content-type') ?? ''
  const voice = contentType.startsWith('multipart/form-data')
  if (!voice && !contentType.startsWith('application/json')) {
    return new Response(null, { status: 415 })
  }

  try {
    const result = await fetch(`https://api.example.invalid/api/v1/${path}`, {
      method: request.method,
      redirect: 'error',
      headers: {
        Authorization: authorization,
        'Content-Type': contentType,
        'Bypass-Tunnel-Reminder': 'true',
        'User-Agent': 'Remy-Mini-App/0.4',
      },
      body: await request.arrayBuffer(),
      signal: AbortSignal.timeout(55000),
    })
    if (result.headers.get('content-type')?.includes('application/json')) {
      return Response.json(await result.json(), {
        status: result.status,
        headers: { 'Cache-Control': 'no-store' },
      })
    }
    console.warn('Unexpected chat upstream response', path, result.status)
  } catch (error) {
    console.warn('Chat upstream failed', path, error.name)
  }
  return Response.json({ detail: 'Remy unavailable' }, { status: 502 })
}
