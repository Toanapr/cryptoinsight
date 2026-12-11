interface PlaceholderPageProps {
  title: string
  description: string
}

/** Stand-in content for a screen that has not been built yet. */
export function PlaceholderPage({ title, description }: PlaceholderPageProps) {
  return (
    <section>
      <h1>{title}</h1>
      <p>{description}</p>
      <p className="muted">This screen is not implemented yet.</p>
    </section>
  )
}
