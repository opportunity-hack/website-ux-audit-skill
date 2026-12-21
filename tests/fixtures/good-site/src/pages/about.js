import Head from "next/head";

export default function About() {
  return (
    <main>
      <Head>
        <title>About Example Hack - since 2013</title>
        <meta name="description" content="Who runs Example Hack, what it costs nonprofits (nothing), and how to reach us." />
        <meta property="og:title" content="About Example Hack - since 2013" />
        <meta property="og:type" content="website" />
        <meta property="og:url" content="https://example.org/about" />
        <meta property="og:image" content="https://example.org/share-about.png" />
        <meta property="og:image:alt" content="Organizers at the 2025 event" />
      </Head>
      <h1>About</h1>
    </main>
  );
}
